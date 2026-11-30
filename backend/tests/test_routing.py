import os
import unittest
from unittest.mock import patch

from app.routing import (
    Edge, Graph, NoRoute, ProviderUnavailable, calculate, cost, distance,
    has_distinct_geometry, load_graph, normalize, polyline, summarize,
    valhalla_candidates, valhalla_leg, valhalla_trip,
)
from app.service import FIXTURE

P=[{"lat":48.4657,"lon":34.9858,"name":"А"},{"lat":48.4498,"lon":35.0457,"name":"1"},
   {"lat":48.4244,"lon":35.0769,"name":"Б"}]

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.graph=load_graph(str(FIXTURE))

    def test_normalization(self):
        self.assertEqual(normalize([20,30,30,20]),(.2,.3,.3,.2))
        for bad in ([0,0,0,0],[-1,3,4,8],[False,1,1,1],[1,2,3],[1,1,1,101],[float("nan"),1,1,1]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                normalize(bad)

    def test_profiles_change_shortest_graph_path(self):
        distance_result=calculate(P,[100,0,0,0],graph=self.graph)
        time_result=calculate(P,[0,100,0,0],graph=self.graph)
        comfort=calculate(P,[0,0,100,0],graph=self.graph)
        signals=calculate(P,[0,0,0,100],graph=self.graph)
        self.assertNotEqual(distance_result["variants"][0]["shape"],time_result["variants"][0]["shape"])
        self.assertLess(distance_result["variants"][0]["km"], time_result["variants"][0]["km"])
        self.assertLess(time_result["variants"][0]["minutes"], distance_result["variants"][0]["minutes"])
        self.assertLessEqual(comfort["variants"][0]["surface_penalty"],time_result["variants"][0]["surface_penalty"])
        self.assertLessEqual(signals["variants"][0]["signal_count"],distance_result["variants"][0]["signal_count"])

    def test_segments_and_alternatives(self):
        result=calculate(P,[25,40,25,10],graph=self.graph,demo=True)
        self.assertTrue(result["demo"])
        self.assertGreaterEqual(len(result["variants"]),2)
        self.assertLessEqual(len(result["variants"]),4)
        best=result["variants"][0]
        self.assertIn([35.0457,48.4498],best["shape"])
        self.assertEqual(len(best["legs"]),2)
        self.assertAlmostEqual(sum(leg["km"] for leg in best["legs"]),best["km"],places=2)
        self.assertTrue(all(has_distinct_geometry(best["shape"],v["shape"]) for v in result["variants"][1:]))

    def test_oneway_and_parallel_edges(self):
        graph=Graph({"nodes":{"a":[48,35,None],"b":[48,35.001,True]},
                     "edges":[["a","b",10,"asphalt"],["a","b",80,"gravel"]]})
        self.assertEqual(graph.path("a","b",(0,1,0,0))[0].surface,"gravel")
        self.assertEqual(graph.path("a","b",(0,0,1,0))[0].surface,"asphalt")
        with self.assertRaises(NoRoute):
            graph.path("b","a",(0,1,0,0))

    def test_signal_dedup_unknown_surface_and_discontinuity(self):
        first=Edge("a","1","2",1000,90,None,True,((48,35),(48,35.02)))
        second=Edge("b","3","2",1000,90,"asphalt",True,((48.01,35),(48,35.02)))
        totals=summarize([[first],[second]],(.25,.25,.25,.25))
        self.assertEqual(totals["signal_count"],1)
        self.assertEqual(totals["surface_coverage"],.5)
        self.assertEqual(totals["surface_penalty"],.275)
        self.assertEqual(totals["cost"],round(cost(first,(.25,)*4)+cost(second,(.25,)*4)-.25,5))
        self.assertEqual(len(totals["lines"]),2)

    def test_snap_far_and_empty_path_and_provider_missing(self):
        with self.assertRaises(NoRoute):
            self.graph.snap({"lat":49,"lon":30})
        with self.assertRaises(NoRoute):
            calculate(P[:1]*2,[1,1,1,1],graph=self.graph)
        with patch.dict(os.environ,{"ROUTING_GRAPH":"","VALHALLA_URL":""}),self.assertRaises(ProviderUnavailable):
            calculate(P,[1,1,1,1])

    def test_valhalla_trace_fallback_and_attribution(self):
        shape=polyline("??o}@o}@")
        self.assertEqual(shape,((0,0),(.001,.001)))
        with self.assertRaises(ValueError):
            polyline("_")
        leg={"shape":"??o}@o}@","summary":{"length":.15,"time":35}}
        with patch("app.routing.fetch_json",return_value={}):
            edge=valhalla_leg("http://router",leg)[0]
        self.assertIsNone(edge.surface)
        self.assertIsNone(edge.signal)
        attrs={"edges":[{"begin_shape_index":0,"end_shape_index":1,"surface":"smooth_paved",
                         "end_node":{"elapsed_time":35,"traffic_signal":True}}]}
        with patch("app.routing.fetch_json",return_value=attrs):
            edge=valhalla_leg("http://router",leg)[0]
        self.assertEqual(edge.surface,"asphalt")
        self.assertTrue(edge.signal)
        self.assertEqual(edge.seconds,35)
        self.assertAlmostEqual(distance(*shape),157.25,places=1)

    def test_valhalla_candidate_generation(self):
        leg={"shape":"??o}@o}@","summary":{"length":.15,"time":35}}
        with patch("app.routing.fetch_json",side_effect=lambda u,_:{"trip":{"legs":[leg]}} if u.endswith("/route") else {} ) as calls:
            valhalla_trip.cache_clear()
            self.assertGreaterEqual(len(list(valhalla_candidates("http://test",P,(.25,)*4))),2)
            self.assertTrue(any(call.args[1].get("costing_options",{}).get("auto",{}).get("shortest") for call in calls.call_args_list))
            valhalla_trip.cache_clear()
