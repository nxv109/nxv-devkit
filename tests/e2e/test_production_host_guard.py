"""The e2e workspace refuses a site URL whose host looks like production."""
import json
import os
import shutil
import subprocess
import unittest

from helpers import TEMPLATE

GUARD = os.path.join(TEMPLATE, "production-host-guard.ts")
NODE = shutil.which("node")


def node_supports_type_stripping():
    if not NODE:
        return False
    major, minor = (int(part) for part in subprocess.run(
        [NODE, "-p", "process.versions.node"], capture_output=True, text=True).stdout.split(".")[:2])
    return (major, minor) >= (22, 6)


def run_guard(script, env_extra=None):
    env = {k: v for k, v in os.environ.items() if k != "E2E_ALLOW_HOST"}
    env.update(env_extra or {})
    code = "import * as guard from %s;\n%s" % (json.dumps(GUARD), script)
    proc = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "--input-type=module",
                           "-e", code], capture_output=True, text=True, env=env)
    return proc


@unittest.skipUnless(node_supports_type_stripping(), "needs Node >= 22.6 for TypeScript type stripping")
class ProductionHostGuardTest(unittest.TestCase):
    def looks_like_production(self, hosts):
        proc = run_guard("console.log(JSON.stringify(%s.map(guard.looksLikeProductionHost)));" % json.dumps(hosts))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_production_words_as_whole_host_parts(self):
        hosts = ["prod.shop.example", "shop-prod.example", "api.production.example", "live.shop.example",
                 "shop.prd.example", "PROD.shop.example"]
        self.assertEqual(self.looks_like_production(hosts), [True] * len(hosts))

    def test_staging_local_and_words_inside_other_words(self):
        hosts = ["stg.shop.example", "localhost", "127.0.0.1", "product.example", "delivery.example",
                 "livestream.example", "proddy.example", "staging-live2.example"]
        self.assertEqual(self.looks_like_production(hosts), [False] * len(hosts))

    def test_assert_throws_with_site_and_host(self):
        proc = run_guard("guard.assertNotProductionURL('shop-web', 'https://prod.shop.example/news');")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("shop-web", proc.stderr)
        self.assertIn("prod.shop.example", proc.stderr)

    def test_assert_passes_staging_and_missing_url(self):
        proc = run_guard("guard.assertNotProductionURL('shop-web', 'https://stg.shop.example/');"
                         "guard.assertNotProductionURL('shop-web', undefined);")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_allow_host_must_match_exactly(self):
        script = "guard.assertNotProductionURL('shop-web', 'https://live-demo.shop.example/');"
        self.assertEqual(run_guard(script, {"E2E_ALLOW_HOST": "LIVE-demo.shop.example"}).returncode, 0)
        self.assertNotEqual(run_guard(script, {"E2E_ALLOW_HOST": "shop.example"}).returncode, 0)


if __name__ == "__main__":
    unittest.main()
