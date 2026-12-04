// Optional Editor-only checker. Copy into Assets/Editor/HarnessGame/ to activate.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace HarnessGame.Editor
{
    public static class AssetAudit
    {
        [Serializable]
        private class Spec
        {
            public int schema;
            public string phase;
            public string expectedBuildTarget;
            public Rule[] assets;
        }

        [Serializable]
        private class Rule
        {
            public string path;
            public Vector3 minSize;
            public Vector3 maxSize;
            public int maxTriangles;
            public int maxTextureDimension;
            public string materials; // required or optional
            public string solidCollider; // required or optional
        }

        [Serializable]
        private class Result
        {
            public string asset;
            public string dependencyHash;
            public Vector3 measuredSize;
            public long triangles;
            public int renderMeshes;
            public int largestTextureDimension;
            public int solidColliders;
            public List<string> failures = new List<string>();
            public bool passed { get { return failures.Count == 0; } }
        }

        [Serializable]
        private class Report
        {
            public int schema = 1;
            public string phase;
            public string checkedUtc;
            public string unityVersion;
            public string buildTarget;
            public string applicationVersion;
            public string result;
            public string runtimePerformance = "pending";
            public string visualQuality = "pending";
            public List<Result> assets = new List<Result>();
        }

        private static string Arg(string name)
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, name);
            if (i < 0 || i + 1 >= args.Length || !Path.IsPathRooted(args[i + 1]))
                throw new ArgumentException(name + " requires an absolute path.");
            return Path.GetFullPath(args[i + 1]);
        }

        // Called by -batchmode -executeMethod. A new report identifies this invocation.
        public static void Run()
        {
            int exitCode = 2;
            try
            {
                string reportPath = Arg("-harnessReport");
                if (File.Exists(reportPath)) throw new IOException("Use a fresh report path.");
                var spec = JsonUtility.FromJson<Spec>(File.ReadAllText(Arg("-harnessSpec")));
                var target = EditorUserBuildSettings.activeBuildTarget.ToString();
                if (spec == null || spec.schema != 1 || string.IsNullOrWhiteSpace(spec.phase) ||
                    spec.assets == null || spec.assets.Length == 0 || spec.expectedBuildTarget != target)
                    throw new ArgumentException("Invalid spec or different active build target: " + target);
                var report = new Report {
                    phase = spec.phase, checkedUtc = DateTime.UtcNow.ToString("o"),
                    unityVersion = Application.unityVersion, buildTarget = target,
                    applicationVersion = PlayerSettings.bundleVersion
                };
                var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var rule in spec.assets)
                {
                    Validate(rule);
                    if (!seen.Add(rule.path)) throw new ArgumentException("Duplicate asset: " + rule.path);
                    report.assets.Add(Inspect(rule));
                }
                bool passed = report.assets.All(item => item.passed);
                report.result = passed ? "pass" : "fail";
                Directory.CreateDirectory(Path.GetDirectoryName(reportPath));
                string temporary = reportPath + "." + Guid.NewGuid().ToString("N") + ".tmp";
                try
                {
                    File.WriteAllText(temporary, JsonUtility.ToJson(report, true));
                    File.Move(temporary, reportPath);
                }
                finally { if (File.Exists(temporary)) File.Delete(temporary); }
                Debug.Log("Harness asset audit " + report.result + ": " + reportPath);
                exitCode = passed ? 0 : 1;
            }
            catch (Exception ex) { Debug.LogError("Harness asset audit: " + ex); }
            EditorApplication.Exit(exitCode);
        }

        private static void Validate(Rule rule)
        {
            if (rule == null || string.IsNullOrEmpty(rule.path) || !rule.path.StartsWith("Assets/", StringComparison.Ordinal)
                || rule.path.Contains("\\") || rule.path.Split('/').Any(s => s == "" || s == "." || s == ".."))
                throw new ArgumentException("Expected a project-relative imported asset path under Assets/.");
            if (rule.maxTriangles <= 0 || rule.maxTextureDimension <= 0 ||
                !Policy(rule.materials) || !Policy(rule.solidCollider))
                throw new ArgumentException("Invalid budgets or component policies for " + rule.path);
            for (int axis = 0; axis < 3; axis++)
            {
                var min = rule.minSize[axis];
                var max = rule.maxSize[axis];
                if (!(min >= 0 && max > 0 && max >= min) || float.IsInfinity(max))
                    throw new ArgumentException("Invalid bounds range for " + rule.path);
            }
        }

        private static bool Policy(string value) { return value == "required" || value == "optional"; }

        private static Result Inspect(Rule rule)
        {
            var r = new Result { asset = rule.path };
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(rule.path);
            if (prefab == null) { r.failures.Add("Asset is missing or did not import as a GameObject."); return r; }
            r.dependencyHash = AssetDatabase.GetAssetDependencyHash(rule.path).ToString();
            var bounds = new Bounds();
            var textures = new HashSet<Texture>();
            foreach (var renderer in prefab.GetComponentsInChildren<Renderer>(true))
            {
                Mesh mesh;
                Bounds local;
                var skin = renderer as SkinnedMeshRenderer;
                if (skin != null) { mesh = skin.sharedMesh; local = skin.localBounds; }
                else if (renderer is MeshRenderer)
                {
                    var filter = renderer.GetComponent<MeshFilter>();
                    mesh = filter != null ? filter.sharedMesh : null;
                    local = mesh != null ? mesh.bounds : new Bounds();
                }
                else continue;

                if (mesh == null) { r.failures.Add(renderer.name + ": missing render mesh."); continue; }
                IncludeBounds(ref bounds, r.renderMeshes == 0, renderer.transform, local);
                r.renderMeshes++;
                for (int sub = 0; sub < mesh.subMeshCount; sub++)
                {
                    long indices = mesh.GetIndexCount(sub);
                    switch (mesh.GetTopology(sub))
                    {
                        case MeshTopology.Triangles: r.triangles += indices / 3; break;
                        case MeshTopology.Quads: r.triangles += (indices / 4) * 2; break;
                    }
                }
                var materials = renderer.sharedMaterials;
                if (rule.materials == "required" && (materials.Length == 0 || materials.Length < mesh.subMeshCount))
                    r.failures.Add(renderer.name + ": missing submesh material slots.");
                foreach (var mat in materials)
                {
                    if (mat == null || mat.shader == null || mat.shader.name == "Hidden/InternalErrorShader")
                    {
                        if (rule.materials == "required") r.failures.Add(renderer.name + ": unassigned material or error shader.");
                        continue;
                    }
                    foreach (string property in mat.GetTexturePropertyNames())
                    {
                        var tex = mat.GetTexture(property);
                        if (tex != null && textures.Add(tex))
                            r.largestTextureDimension = Math.Max(r.largestTextureDimension, Math.Max(tex.width, tex.height));
                    }
                }
            }
            r.measuredSize = bounds.size;
            r.solidColliders = prefab.GetComponentsInChildren<Collider>(true).Count(IsActiveSolid);
            if (r.triangles == 0) r.failures.Add("No triangle or quad geometry.");
            if (r.triangles > rule.maxTriangles) r.failures.Add("Triangle budget exceeded.");
            if (r.largestTextureDimension > rule.maxTextureDimension) r.failures.Add("Texture dimension budget exceeded.");
            if (r.solidColliders == 0 && rule.solidCollider == "required") r.failures.Add("No active enabled solid 3D collider.");
            for (int axis = 0; axis < 3; axis++)
                if (!(r.measuredSize[axis] >= rule.minSize[axis] && r.measuredSize[axis] <= rule.maxSize[axis]))
                    r.failures.Add("Size outside agreed range on " + "XYZ"[axis] + ".");
            return r;
        }

        private static bool IsActiveSolid(Collider collider)
        {
            if (!collider.enabled || collider.isTrigger) return false;
            var meshCollider = collider as MeshCollider;
            if (meshCollider != null && meshCollider.sharedMesh == null) return false;
            for (var node = collider.transform; node != null; node = node.parent)
                if (!node.gameObject.activeSelf) return false;
            return true;
        }

        // Aggregate transformed corners so imported root/child rotations and scales are included.
        private static void IncludeBounds(ref Bounds total, bool first, Transform transform, Bounds local)
        {
            for (int corner = 0; corner < 8; corner++)
            {
                var point = new Vector3((corner & 1) == 0 ? local.min.x : local.max.x,
                                        (corner & 2) == 0 ? local.min.y : local.max.y,
                                        (corner & 4) == 0 ? local.min.z : local.max.z);
                point = transform.TransformPoint(point);
                if (first && corner == 0) total = new Bounds(point, Vector3.zero);
                else total.Encapsulate(point);
            }
        }
    }
}
