import test from "node:test";
import assert from "node:assert/strict";

import {TextNormalizer} from "../../../public/js/spelling/utils/TextNormalizer.js";
import {BrailleCell} from "../../../public/js/spelling/braille/BrailleCell.js";
import {BrailleAlphabet} from "../../../public/js/spelling/braille/BrailleAlphabet.js";

test("TextNormalizer normaliza acentos NFD/NFC e maiúsculas em pt-BR", () => {
    assert.equal(TextNormalizer.normalize("AÇÃO"), "ação");
    assert.equal(TextNormalizer.normalize("a\u0301gua"), "água");
});

test("BrailleCell ordena pontos, remove duplicatas e gera caractere Unicode", () => {
    const cell = new BrailleCell([4, 1, 4]);
    assert.deepEqual(cell.dots, [1, 4]);
    assert.equal(cell.has(1), true);
    assert.equal(cell.has(2), false);
    assert.equal(cell.toUnicode(), "⠉");

    const copy = cell.dots;
    copy.push(6);
    assert.deepEqual(cell.dots, [1, 4]);

    const cedilha = new BrailleCell([1, 2, 3, 4, 6]);
    assert.equal(cedilha.toUnicode(), "⠯");
});

test("BrailleCell rejeita pontos fora do intervalo 1..6", () => {
    for (const invalid of [0, 7, -1, 1.5, "1"]) {
        assert.throws(() => new BrailleCell([invalid]), RangeError);
    }
});

test("BrailleAlphabet cobre letras base, acentos em português e descreve células", () => {
    const alphabet = new BrailleAlphabet();

    assert.equal(alphabet.isSupported("a"), true);
    assert.equal(alphabet.isSupported("ç"), true);
    assert.equal(alphabet.isSupported("A\u0303"), true);
    assert.deepEqual(alphabet.cellFor("A\u0303").dots, [3, 4, 5]);

    assert.equal(alphabet.isSupported("-"), false);
    assert.equal(alphabet.cellFor("?"), null);

    assert.equal(
        alphabet.describeWord("cá"),
        "Célula 1: pontos 1, 4. Célula 2: pontos 1, 2, 3, 5, 6"
    );
});
