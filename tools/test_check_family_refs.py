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


class LooseTitles(unittest.TestCase):
    REFS = {"FEDERATION": "draft-x.md"}

    def titles(self, body):
        return list(refs.loose_titles(body, self.REFS))

    def test_respectively(self):
        # Lifecycle cited two core sections this way; check_family_refs
        # missed the first one when it was renamed.
        body = ('The RAS and the API follow the rules of {{FEDERATION}} for that\n'
                'case, in "Redemption Error\nPrecedence" and "Error Responses"\n'
                'respectively: neither accepts the token.')
        self.assertEqual(self.titles(body), [("FEDERATION", "Redemption Error Precedence"),
                                             ("FEDERATION", "Error Responses")])

    def test_list_before_the_reference(self):
        # The last title is followed by the reference and checked as before.
        body = 'See "Grant Validation" and "Agent Resolution" in {{FEDERATION}}.'
        self.assertEqual(self.titles(body), [("FEDERATION", "Grant Validation")])

    def test_colon_inside_a_quoted_heading(self):
        # The colon in the first heading must not end the sentence, or the
        # first title loses the reference its sentence cites.
        body = 'See "Self-Acting Issuance: WAG" and "Error Responses" in {{FEDERATION}}.'
        self.assertEqual(self.titles(body), [("FEDERATION", "Self-Acting Issuance: WAG")])

    def test_values_are_not_titles(self):
        body = 'Introspection answers "active": false and "Bearer" ({{FEDERATION}}).'
        self.assertEqual(self.titles(body), [])

    def test_two_family_references_are_ambiguous(self):
        body = 'See "Grant Validation" in {{OVERSIGHT}} and {{FEDERATION}}.'
        self.assertEqual(list(refs.loose_titles(body, {"FEDERATION": "a.md",
                                                       "OVERSIGHT": "b.md"})), [])


class CommentCitations(unittest.TestCase):
    SRC = (
        "# This reference accepts each grant once (core: Common Grant\n"
        "# Validation, Grant replay).\n"
        "x = 1  # not a citation (core, Grant Protection)\n"
        "y = 2  # an empty scope is omitted (RFC 6749 Section 3.2; core: Redemption\n"
        "      # Checks, step 1)\n"
        "\n"
        "def f():\n"
        '    """A WAG names no act (core: Self-Acting\n'
        '    Redemption: WAG, step 1; oversight: Redemption Opt-In)."""\n'
    )

    def test_wrapped_comment_and_docstring(self):
        self.assertEqual(sorted(refs.comment_citations(self.SRC)), [
            "RFC 6749 Section 3.2; core: Redemption Checks, step 1",
            "core: Common Grant Validation, Grant replay",
            "core: Self-Acting Redemption: WAG, step 1; oversight: Redemption Opt-In"])

    def test_external_segment_first_is_checked(self):
        # The family segment after an RFC is checked; the RFC is not.
        failures = []
        checked = refs.check_source("x", "RFC 6749 Section 3.2; core: Renamed Heading", failures)
        self.assertEqual(checked, 1)
        self.assertEqual(len(failures), 1)


if __name__ == "__main__":
    unittest.main()
