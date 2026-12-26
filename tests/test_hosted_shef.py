import unittest

from pipeline.hosted import parse_hosted_shef, reader


def bulletin(count):
    lines = [reader.TITLE, reader.DATUM, reader.PROVIDER,
             ".E FRDW1 20261226 Z DC202612261045/DH0600/HMIFV/DIH01"]
    for i in range(0, count, 12):
        lines.append(f".E{i // 12 + 1} " + "/".join(["1.000"] * min(12, count - i)) + "/")
    return "\n".join(lines)


class HostedShefTests(unittest.TestCase):
    def test_full_horizon_is_preserved_only_for_acquisition(self):
        text = bulletin(103).removesuffix("1.000/") + "-0.752/"
        values = parse_hosted_shef(text)["stations"]["FRDW1"]["values"]
        self.assertEqual(len(values), 103)
        self.assertEqual(str(values[-1]), "-0.752")
        with self.assertRaises(reader.ContractError):
            reader.parse_shef(text)
        self.assertEqual(parse_hosted_shef(bulletin(102)), reader.parse_shef(bulletin(102)))

    def test_rejects_invalid_or_mixed_horizons(self):
        second = bulletin(102).split(".E ", 1)[1].replace("FRDW1", "PTWW1")
        for text in (bulletin(101), bulletin(104), bulletin(103) + "\n.E " + second,
                     bulletin(103).removesuffix("1.000/") + "NaN/"):
            with self.assertRaises(reader.ContractError):
                parse_hosted_shef(text)
