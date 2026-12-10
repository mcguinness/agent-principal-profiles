#!/usr/bin/env python3
"""Tests for tools/check_family_refs.py.

Usage: python3 tools/test_check_family_refs.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_family_refs as refs  # noqa: E402

HEADINGS = ["Agent Resolution", "Profile Applicability", "Grant Validation",
            "Self-Acting Redemption: WAG",
            "Common Grant Claims, Lifetime, and Response"]

DRAFT = """---
title: Example
--- abstract

An abstract.

--- middle

# Introduction

~~~
 IdP -> RAS
~~~
{: #overview-figure title="One governed transaction"}

| Role | Path |
|---|---|
| IdP | Issuance |
{: #role-table title="Mandatory path by role"}

~~~
 RAS -> API
~~~
{: title="Figure #1, the 'redemption #2' step" #quoted-hash-figure}

## Agent Resolution {#identity}

## Renewal and Negative Tests

~~~
## Not a heading {#not-an-anchor}
~~~
"""


class NamesHeading(unittest.TestCase):
    def test_complete_title(self):
        self.assertTrue(refs.names_heading("Grant Validation", HEADINGS))

    def test_parenthetical_detail(self):
        self.assertTrue(refs.names_heading("Grant Validation (Actor)", HEADINGS))

    def test_comma_detail(self):
        self.assertTrue(refs.names_heading("Self-Acting Redemption: WAG, step 1", HEADINGS))

    def test_part_before_a_comma(self):
        self.assertTrue(refs.names_heading("Common Grant Claims", HEADINGS))

    def test_heading_followed_by_a_space_is_a_different_title(self):
        # A renamed or removed subsection must not pass because its parent
        # heading is a prefix of its title (N36 cites this one).
        self.assertFalse(refs.names_heading("Agent Resolution Input Validation", HEADINGS))
        self.assertFalse(refs.names_heading(
            "Profile Applicability and Downgrade Prevention", HEADINGS))

    def test_detail_needs_a_comma(self):
        self.assertFalse(refs.names_heading("Self-Acting Redemption: WAG step 1", HEADINGS))

    def test_partial_title_needs_a_comma(self):
        self.assertFalse(refs.names_heading("Common Grant", HEADINGS))


class Anchors(unittest.TestCase):
    def setUp(self):
        self.headings, self.anchors = refs.parse_text(DRAFT)

    def test_figure_block_attribute_list(self):
        self.assertIn("overview-figure", self.anchors)

    def test_table_block_attribute_list(self):
        self.assertIn("role-table", self.anchors)

    def test_hash_inside_a_quoted_value_is_not_an_anchor(self):
        # Kramdown emits quoted-hash-figure; "#1" and "#2" are title text.
        self.assertIn("quoted-hash-figure", self.anchors)
        self.assertNotIn("1", self.anchors)
        self.assertNotIn("2", self.anchors)

    def test_heading_anchor_and_generated_identifier(self):
        self.assertIn("identity", self.anchors)
        self.assertIn("renewal-and-negative-tests", self.anchors)

    def test_fenced_block_ignored(self):
        self.assertNotIn("not-an-anchor", self.anchors)
        self.assertNotIn("Not a heading", self.headings)


if __name__ == "__main__":
    unittest.main()
