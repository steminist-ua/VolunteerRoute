from pathlib import Path
import tempfile
import unittest
from data.scripts.import_osm import convert

class ImportTests(unittest.TestCase):
    def test_roads_only_access_direction_and_surface(self):
        xml="""<osm><node id="1" lat="48" lon="35"/><node id="2" lat="48" lon="35.01"><tag k="highway" v="traffic_signals"/></node>
        <node id="3" lat="48" lon="35.02"/><way><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="oneway" v="-1"/>
        <tag k="surface" v="asphalt"/><tag k="maxspeed" v="30 mph"/></way>
        <way><nd ref="2"/><nd ref="3"/><tag k="highway" v="service"/><tag k="access" v="private"/></way></osm>"""
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"road.osm"
            path.write_text(xml)
            graph=convert(path,"OSM QA")
        self.assertEqual(graph["edges"],[["2","1",48,"asphalt"]])
        self.assertTrue(graph["nodes"]["2"][2])
        self.assertNotIn("3",graph["nodes"])

    def test_signal_index_spatial_match(self):
        from unittest.mock import patch
        from data.scripts.import_signals import build
        from app.routing import Edge, augment_signals
        xml="""<osm><node id="1" lat="48" lon="35.001"><tag k="highway" v="traffic_signals"/></node>
        <node id="2" lat="48.002" lon="35.001"><tag k="highway" v="traffic_signals"/></node></osm>"""
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"nodes.osm"
            path.write_text(xml)
            index=Path(temp)/"signals.sqlite3"
            build(path,index)
            e=Edge("1","a","b",300,30,None,None,((48,35),(48,35.004)))
            with patch.dict("os.environ",{"SIGNAL_INDEX":str(index)}):
                match=augment_signals([e])[0]
            self.assertEqual(match.signal_ids,("osm:1",))
