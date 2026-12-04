"""End-to-end Editor integration check. Set UNITY_EDITOR to a licensed desktop Editor executable."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EDITOR = os.environ.get("UNITY_EDITOR")
MAKE_FIXTURES = """
using UnityEditor;
using UnityEngine;
public static class HarnessAuditFixtures {
    public static void Make() {
        var cube = GameObject.CreatePrimitive(PrimitiveType.Cube);
        try {
            cube.transform.localScale = new Vector3(1, 2, 3);
            PrefabUtility.SaveAsPrefabAsset(cube, "Assets/Good.prefab");
            cube.GetComponent<Collider>().enabled = false;
            cube.GetComponent<MeshRenderer>().sharedMaterial = null;
            PrefabUtility.SaveAsPrefabAsset(cube, "Assets/Bad.prefab");
        } finally { Object.DestroyImmediate(cube); }
        AssetDatabase.SaveAssets();
        System.IO.File.WriteAllText(System.IO.Path.Combine(Application.dataPath, "../audit-target.txt"),
                                  EditorUserBuildSettings.activeBuildTarget.ToString());
    }
}
"""


@unittest.skipUnless(EDITOR, "Set UNITY_EDITOR to run a real Unity asset import audit")
class UnityAssetChecks(unittest.TestCase):
    def test_imported_prefab_metrics_and_failed_requirements(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            project = temp / "game"
            def unity(*arguments):
                log = temp / "editor.log"
                process = subprocess.run([EDITOR, "-batchmode", "-nographics", "-logFile", str(log),
                                          *arguments], timeout=600)
                return process.returncode, log.read_text(encoding="utf-8", errors="replace")[-8000:]

            code, log = unity("-createProject", str(project), "-quit")
            self.assertEqual(code, 0, log)
            source = project / "Assets/Editor"
            source.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "unity/HarnessAssetAudit.cs", source / "HarnessAssetAudit.cs")
            (source / "HarnessAuditFixtures.cs").write_text(MAKE_FIXTURES, encoding="utf-8")
            code, log = unity("-projectPath", str(project), "-executeMethod", "HarnessAuditFixtures.Make", "-quit")
            self.assertEqual(code, 0, log)
            spec = json.loads((ROOT / "unity/asset-check.example.json").read_text(encoding="utf-8"))
            spec["expectedBuildTarget"] = (project / "audit-target.txt").read_text(encoding="utf-8-sig")
            rule = dict(spec["assets"][0], path="Assets/Good.prefab", maxTriangles=12,
                        maxTextureDimension=16384,
                        minSize={"x": .99, "y": 1.99, "z": 2.99},
                        maxSize={"x": 1.01, "y": 2.01, "z": 3.01})
            for label, rules, expected_code in (("pass", [rule], 0), ("fail", [rule, dict(
                    rule, path="Assets/Bad.prefab", maxTriangles=11)], 1)):
                spec["assets"] = rules
                spec_path = temp / "spec.json"
                spec_path.write_text(json.dumps(spec), encoding="utf-8")
                report = temp / (label + ".json")
                code, log = unity("-projectPath", str(project), "-executeMethod", "HarnessGame.Editor.AssetAudit.Run",
                                  "-harnessSpec", str(spec_path), "-harnessReport", str(report))
                self.assertEqual(code, expected_code, log)
                value = json.loads(report.read_text(encoding="utf-8-sig"))
                self.assertEqual(value["result"], label)
                self.assertEqual(value["assets"][0]["triangles"], 12)
                self.assertEqual(value["assets"][0]["solidColliders"], 1)
                self.assertEqual(value["assets"][0]["failures"], [])
                self.assertEqual(value["runtimePerformance"], "pending")
                if label == "fail":
                    failures = " ".join(value["assets"][1]["failures"]).lower()
                    for defect in ("triangle", "material", "collider"):
                        self.assertIn(defect, failures)
