import unittest
from unittest.mock import patch
from app.heigit import lookup, request_leg
from app.routing import calculate

class HeiGITTests(unittest.TestCase):
    @patch.dict("os.environ",{"HEIGIT_API_KEY":"test","VALHALLA_URL":"","ROUTING_GRAPH":""})
    def test_route_and_surface(self):
        self.addCleanup(request_leg.cache_clear)
        route={"geometry":{"coordinates":[[35,48],[35.01,48],[35.02,48]]},
               "properties":{"summary":{"distance":1500,"duration":100},
                             "extras":{"surface":{"values":[[0,1,3],[1,2,10]]}}}}
        points=[{"lat":48,"lon":35},{"lat":48,"lon":35.02}]
        with patch("app.routing.fetch_json",return_value={"features":[route]}) as fetch:
            result=calculate(points,[25,40,25,10])
        self.assertEqual(result["variants"][0]["km"],1.5)
        self.assertEqual(result["variants"][0]["surface_coverage"],1)
        self.assertIn("HeiGIT",result["source"])
        self.assertTrue(fetch.call_args_list[0].args[1]["alternative_routes"])

    @patch.dict("os.environ",{"HEIGIT_API_KEY":"test"})
    def test_addresses_stay_in_ukraine(self):
        self.addCleanup(lookup.cache_clear)
        geometry={"coordinates":[35,48]}
        features=[{"geometry":geometry,"properties":{"name":"Дніпро","label":"Дніпро, Україна","country_a":code}}
                  for code in ("UKR","POL")]
        with patch("app.routing.fetch_json",return_value={"features":features}):
            self.assertEqual(len(lookup("search","text=Dnipro")),1)
