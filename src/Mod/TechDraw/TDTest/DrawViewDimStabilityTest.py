#!/usr/bin/env python3

import FreeCAD
import unittest

from .TechDrawTestUtilities import createPageWithSVGTemplate


class DrawViewDimStabilityTest(unittest.TestCase):
    """Regression test for issue #19871: dimension references must survive a
    CoarseView (HLR projector) toggle without going to zero."""

    def setUp(self):
        FreeCAD.newDocument("TDDimStability")
        FreeCAD.setActiveDocument("TDDimStability")
        FreeCAD.ActiveDocument = FreeCAD.getDocument("TDDimStability")
        self.document = FreeCAD.ActiveDocument

        box = self.document.addObject("Part::Box", "Box")
        box.Length = 20.0
        box.Width = 10.0
        box.Height = 30.0

        self.page = createPageWithSVGTemplate(self.document)
        self.page.Scale = 1.0

        self.view = self.document.addObject("TechDraw::DrawViewPart", "View")
        self.page.addView(self.view)
        self.view.Source = [box]
        self.view.CoarseView = False
        self.document.recompute()

    def tearDown(self):
        FreeCAD.closeDocument("TDDimStability")

    def _firstHorizontalEdgeName(self):
        edges = self.view.getVisibleEdges()
        for i, edge in enumerate(edges):
            if edge.Length > 0.0 and len(edge.Vertexes) == 2:
                return "Edge" + str(i), edge.Length
        self.fail("No usable visible edge on view")
        return None, 0.0

    def testDimensionSurvivesCoarseViewToggle(self):
        """Creating a dim under exact HLR and toggling to coarse HLR must keep
        the dimension resolvable (not zero)."""
        edge_name, _length = self._firstHorizontalEdgeName()
        dim = self.document.addObject("TechDraw::DrawViewDimension", "Dimension")
        self.page.addView(dim)
        dim.Type = "Distance"
        dim.References2D = [(self.view, edge_name)]
        self.document.recompute()
        self.assertTrue("Up-to-date" in dim.State)
        initial_value = dim.getRawValue()
        self.assertGreater(initial_value, 0.0)
        # One sub, so exactly one fingerprint should have been captured.
        self.assertEqual(len(dim.ReferenceFingerprints2D), 1)
        self.assertTrue(dim.ReferenceFingerprints2D[0].startswith("G|"))
        captured_fp = dim.ReferenceFingerprints2D[0]

        # Toggle to coarse -- HLR re-runs with a different edge set. The dim
        # either still resolves directly, or is repaired via fingerprint.
        self.view.CoarseView = True
        self.document.recompute()
        self.assertTrue("Up-to-date" in dim.State)
        self.assertGreater(dim.getRawValue(), 0.0)

        # Toggle back to exact -- the dim should recover the original edge.
        self.view.CoarseView = False
        self.document.recompute()
        self.assertTrue("Up-to-date" in dim.State)
        self.assertAlmostEqual(dim.getRawValue(), initial_value, places=3)
        # Fingerprint should still be populated (possibly refreshed).
        self.assertEqual(len(dim.ReferenceFingerprints2D), 1)
        self.assertTrue(dim.ReferenceFingerprints2D[0].startswith("G|"))
        _ = captured_fp  # reserved for future strict-match assertion


if __name__ == "__main__":
    unittest.main()
