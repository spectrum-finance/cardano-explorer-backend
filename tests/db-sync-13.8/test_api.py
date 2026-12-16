"""Run against the local API after loading fixture.sql into an empty database."""

import argparse
import json
import time
import unittest
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

SOURCE = "a" * 64
SPEND = "b" * 64
SOURCE_ADDRESS = "addr1w8xvenxvenxvenxvenxvenxvenxvenxvenxvenxvenxvenqk3duvm"
ADDRESS = "addr1v8wamhwamhwamhwamhwamhwamhwamhwamhwamhwamhwamhg5lzsj2"
CRED = "d" * 56
TEST = "ab" * 28 + ".TEST"
OTHER = "cd" * 28 + ".OTHER"


class ExplorerTest(unittest.TestCase):
    base_url = "http://127.0.0.1:8081"
    client = build_opener(ProxyHandler({}))

    @classmethod
    def setUpClass(cls):
        for attempt in range(30):
            try:
                with cls.client.open(cls.base_url + "/v1/blocks/bestBlock", timeout=2):
                    return
            except (URLError, OSError):
                if attempt == 29:
                    raise
                time.sleep(1)

    def api(self, path, body=None, prefix=""):
        data = None if body is None else json.dumps(body).encode()
        request = Request(self.base_url + prefix + "/v1/" + path, data, {"Content-Type": "application/json"})
        with self.client.open(request, timeout=10) as response:
            self.assertEqual(response.status, 200)
            return json.load(response)

    def test_network_params(self):
        params = self.api("networkParams")
        self.assertEqual(self.api("networkParams", prefix="/cardano/mainnet"), params)
        self.assertEqual(params["network"], "mainnet")
        self.assertEqual(params["sysstart"], "2017-09-23T21:44:51+0000")
        self.assertEqual(params["pparams"]["protocolVersion"]["major"], 11)
        self.assertEqual(params["pparams"]["txFeePerByte"], 44)
        self.assertEqual(params["pparams"]["coinsPerUtxoByte"], 4310)

    def test_blocks(self):
        block = self.api("blocks/bestBlock")
        self.assertEqual(block["blockNo"], 9)
        self.assertEqual(block["blockHash"], "02" * 32)
        # v1 takes the internal block id for this endpoint.
        page = self.api("transactions/byBlockHeight/12")
        self.assertEqual([tx["hash"] for tx in page["items"]], [SPEND])

    def test_transaction_and_batch(self):
        page = self.api("transactions?limit=2")
        self.assertEqual(page["total"], 2)
        batch = {tx["hash"]: tx for tx in page["items"]}
        self.assertIsNone(batch[SOURCE]["metadata"]["json"])
        self.assertEqual(batch[SOURCE]["metadata"]["raw"], "a1046100")
        for tx in (self.api("transactions/" + SPEND), batch[SPEND]):
            self.assertEqual(tx["blockHash"], "02" * 32)
            self.assertEqual(tx["metadata"]["key"], 674)
            self.assertEqual(tx["metadata"]["json"], {"msg": ["Fixture"]})
            tx_input, = tx["inputs"]
            spent = tx_input["out"]
            self.assertEqual(spent["blockHash"], "01" * 32)
            self.assertEqual(spent["txHash"], SOURCE)
            self.assertEqual(spent["spentByTxHash"], SPEND)
            self.assertEqual(spent["value"][1]["nameHex"], "54455354")
            self.assertEqual(spent["value"][1]["quantity"], 123)
            redeemer = tx_input["redeemer"]
            self.assertEqual(redeemer["data"], {"int": 42})
            self.assertEqual(redeemer["dataBin"], "182a")
            self.assertIsNone(redeemer["fee"])
            self.assertIsNone(redeemer["scriptHash"])

    def test_stream_and_documentation(self):
        for path, expected in [("transactions/stream?limit=2", SPEND), ("docs/openapi", "networkParams")]:
            with self.subTest(path=path):
                with self.client.open(self.base_url + "/v1/" + path, timeout=10) as response:
                    self.assertIn(expected, response.read().decode())

    def test_outputs(self):
        self.assertEqual(len(self.api("outputs?limit=4")), 3)
        self.assertEqual(self.api("outputs/unspent?limit=2")["total"], 2)
        self.assertEqual(self.api(f"outputs/{SOURCE}:0")["spentByTxHash"], SPEND)
        out = self.api(f"outputs/{SPEND}:0")
        self.assertIsNone(out["spentByTxHash"])
        self.assertEqual(out["data"], {"constructor": 0, "fields": []})
        self.assertEqual(out["dataBin"], "d87980")
        self.assertEqual(out["refScriptHash"], "c" * 56)
        tokens = {asset["nameHex"]: asset["quantity"] for asset in out["value"][1:]}
        self.assertEqual(tokens, {"54455354": 100, "4f54484552": 7, "412e42": 3, "": 4})
        plain = self.api(f"outputs/{SPEND}:1")
        self.assertEqual(plain["value"][0]["jsQuantity"], "10000000")
        for key in ("data", "dataHash", "dataBin", "refScriptHash"):
            self.assertIsNone(plain[key])

    def test_address_filters(self):
        page = self.api("transactions/byAddress/" + ADDRESS)
        self.assertEqual(page["total"], 1)
        self.assertEqual([tx["hash"] for tx in page["items"]], [SPEND])
        # The source address occurs only in a spent output. Include its spender.
        page = self.api("transactions/byAddress/" + SOURCE_ADDRESS)
        self.assertEqual(page["total"], 2)
        self.assertCountEqual([tx["hash"] for tx in page["items"]], [SOURCE, SPEND])
        self.assertEqual(self.api("outputs/unspent/byAddr/" + SOURCE_ADDRESS)["total"], 0)
        txs = self.api("transactions/byPaymentCred/" + CRED)
        self.assertEqual([tx["hash"] for tx in txs], [SPEND])
        page = self.api(f"outputs/unspent/byAddr/{ADDRESS}?limit=1")
        self.assertEqual(page["total"], 2)
        self.assertEqual(len(page["items"]), 1)
        empty = self.api(f"outputs/unspent/byAddr/{ADDRESS}?offset=2")
        self.assertEqual(empty, {"items": [], "total": 2})
        page = self.api(f"outputs/unspent/byPaymentCred/{CRED}?offset=1&limit=1&ordering=asc")
        self.assertEqual(page["total"], 2)
        self.assertEqual([out["index"] for out in page["items"]], [1])
        page = self.api("outputs/unspent/indexed?minIndex=203&limit=2")
        self.assertEqual([out["globalIndex"] for out in page["items"]], [203])

    def test_mint_and_burn(self):
        asset = self.api("assets/info/" + TEST)
        self.assertEqual(asset["quantity"], 100)
        self.assertEqual(asset["jsQuantity"], "100")
        page = self.api("outputs/unspent/byAsset/" + TEST)
        self.assertEqual(page["total"], 1)
        self.assertEqual([out["txHash"] for out in page["items"]], [SPEND])

    def test_asset_names(self):
        for ref, amount in [("ef" * 28 + ".A.B", 3), ("ff" * 28 + ".", 4)]:
            with self.subTest(asset=ref):
                self.assertEqual(self.api("assets/info/" + ref)["quantity"], amount)
                page = self.api("outputs/unspent/byAsset/" + ref)
                self.assertEqual([out["globalIndex"] for out in page["items"]], [202])

    def test_search(self):
        # Both policies and names occur, but neither swapped pair exists.
        swapped = ["ab" * 28 + ".OTHER", "cd" * 28 + ".TEST"]
        for filters, expected in [
            ({}, [202, 203]),
            ({"containsAllOf": [TEST, OTHER]}, [202]),
            ({"containsAllOf": [TEST, swapped[0]]}, []),
            ({"containsAnyOf": [TEST, swapped[0]]}, [202]),
            ({"containsAnyOf": swapped}, []),
            ({"containsAllOf": [TEST], "containsAnyOf": swapped}, []),
        ]:
            with self.subTest(filters=filters):
                page = self.api("outputs/unspent/search", {"paymentCred": CRED, **filters})
                self.assertEqual(page["total"], len(expected))
                self.assertEqual([out["globalIndex"] for out in page["items"]], expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default=ExplorerTest.base_url)
    ExplorerTest.base_url = parser.parse_args().base_url.rstrip("/")
    unittest.main(argv=[__file__], verbosity=2)
