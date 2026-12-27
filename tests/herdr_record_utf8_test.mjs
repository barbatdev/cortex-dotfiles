// OSC 7501 titles and messages must not break either sidebar's card model.
import { test } from "node:test";
import assert from "node:assert/strict";

for (const mod of ["refactoria-agents", "refactoria-spaces"]) {
  const { decodeB64, parseRecords, buildCard } = await import(`../herdr/desktop/mods/${mod}/model.js`);
  const invalid = [
    ["high surrogate", [0xed, 0xa0, 0x80]],
    ["low surrogate", [0xed, 0xbf, 0xbf]],
    ["past U+10FFFF", [0xf4, 0x90, 0x80, 0x80]],
    ["invalid lead byte", [0xf8, 0x88, 0x80, 0x80, 0x80]],
    ["overlong two-byte form", [0xc0, 0xaf]],
    ["overlong three-byte form", [0xe0, 0x80, 0xaf]],
    ["overlong four-byte form", [0xf0, 0x80, 0x80, 0xaf]],
    ["truncated sequence", [0xe2, 0x82]],
    ["bad continuation", [0xe2, 0x28, 0xa1]],
  ];
  for (const [name, bytes] of invalid) {
    test(`${mod}: ${name} preserves raw record titles and messages`, () => {
      const encoded = Buffer.from(bytes).toString("base64");
      for (const input of [encoded, encoded.replace(/=+$/, "")]) {
        assert.equal(decodeB64(input), input);
        const records = {
          todo: { title: input, state: "working", progress: 25 },
          "bg/job": { title: input, msg: input, state: "error" },
        };
        const parsed = parseRecords(records);
        assert.equal(parsed.todo.title, input);
        assert.deepEqual(parsed.jobs, [{ id: "job", name: input, msg: input, state: "error" }]);
        const card = buildCard({ agent: { title: "Terminal" }, records });
        assert.equal(card.status, "failed");
        assert.equal(card.task.title, input);
      }
    });
  }
  test(`${mod}: valid UTF-8 boundaries and plain text retain existing behavior`, () => {
    const text = "\u0000\u007f\u0080\u07ff\u0800\ud7ff\ue000\uffff\u{10000}\u{10ffff} café 🚀";
    const encoded = Buffer.from(text).toString("base64");
    assert.equal(decodeB64(encoded), text);
    assert.equal(decodeB64(encoded.replace(/=+$/, "")), text);
    assert.equal(decodeB64("plain text!"), "plain text!");
    assert.equal(decodeB64(""), "");
    assert.equal(decodeB64(undefined), "");
    const records = { todo: { title: encoded, state: "working", progress: 25 } };
    assert.equal(parseRecords(records).todo.title, text);
    const card = buildCard({ agent: { title: "Terminal" }, records });
    assert.equal(card.status, "working");
    assert.equal(card.task.title, text);
  });
}
