import unittest

from nonprofit_crop_service import CampaignImage, requested_variants


class VariantDecisionTest(unittest.TestCase):
    def test_campaign_workflow_selects_the_three_layouts(self) -> None:
        item = CampaignImage("image_123", "spring-meals", True, True, True)
        self.assertEqual(
            requested_variants(item),
            {"donor_receipt": "4:3", "volunteer_reminder": "1:1", "campaign_report": "16:9"},
        )

    def test_unlabelled_image_has_a_report_default(self) -> None:
        item = CampaignImage("image_123", "spring-meals")
        self.assertEqual(requested_variants(item), {"campaign_report": "16:9"})


if __name__ == "__main__":
    unittest.main()
