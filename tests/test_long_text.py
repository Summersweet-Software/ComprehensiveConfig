import unittest

from comprehensiveconfig import ConfigSpec, JsonWriter, TomlWriter, spec


class TestLongText(unittest.TestCase):
    def test_default_and_assignment(self):
        class Message(ConfigSpec, auto_load=False):
            body = spec.LongText("first\nsecond", doc="Message body")

        message = Message()
        self.assertEqual(message.body, "first\nsecond")
        self.assertEqual(
            TomlWriter.dumps(message),
            'body = """\nfirst\nsecond"""  # Message body',
        )
        message.body = "new\nbody"
        with self.assertRaises(ValueError):
            message.body = 12
        self.assertEqual(message.body, "new\nbody")

    def test_explicit_regex(self):
        field = spec.LongText(regex=r"ok\n\d+")
        self.assertEqual(field("ok\n42"), "ok\n42")
        with self.assertRaises(ValueError):
            field("ok\nno")
        with self.assertRaises(ValueError):
            spec.Text()("first\nsecond")

    def test_round_trip(self):
        class Message(ConfigSpec, auto_load=False):
            title = spec.Text("Subject")
            body = spec.LongText()

        for body in ("", "one", "\n\n", "\nfirst\nlast\n", '"""\\n\\\n\t\r\n\x00\x7f雪'):
            for writer in (TomlWriter, JsonWriter):
                with self.subTest(writer=writer, body=body):
                    fields = {"title": "Reader's \"notes\" \\ draft", "body": body}
                    encoded = writer.dumps(Message(fields))
                    self.assertEqual(writer.loads(encoded), fields)

    def test_standalone_field(self):
        field = spec.LongText("first\nsecond", name="body")
        self.assertEqual(
            TomlWriter.loads(TomlWriter.dumps(field)), {"body": "first\nsecond"}
        )
        self.assertEqual(JsonWriter.loads(JsonWriter.dumps(field)), "first\nsecond")

    def test_collection_values(self):
        class Messages(ConfigSpec, auto_load=False):
            bodies = spec.List(inner_type=spec.LongText())
            notes = spec.Table(key_type=spec.Text(), value_type=spec.LongText())

        fields = {"bodies": ["a\nb"], "notes": {"intro": "x\ny"}}
        messages = Messages(fields)
        toml = TomlWriter.dumps(messages)
        self.assertIn('"""\na\nb"""', toml)
        self.assertIn('"""\nx\ny"""', toml)
        self.assertEqual(TomlWriter.loads(toml), fields)
        self.assertEqual(JsonWriter.loads(JsonWriter.dumps(messages)), fields)
