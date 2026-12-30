import { computeUtf8Sha256, sha256BytesFallback } from './sha256';

describe('computeUtf8Sha256', () => {
  it('computes the standard SHA-256 digest for empty input', async () => {
    const digest = await computeUtf8Sha256('');
    expect(digest).toBe(
      'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
    );
  });

  it('computes the standard SHA-256 digest for ASCII text', async () => {
    const digest = await computeUtf8Sha256('abc');
    expect(digest).toBe(
      'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
    );
  });

  it('computes exact UTF-8 SHA-256 for accented Portuguese narrative text', async () => {
    const narrative = 'Painel solto. Ação realizada.';
    const expected =
      '36fa648b361cde0957cb1ef444954b8b55a5dedbc946a5f98457a18f2a2765ba';

    const digest = await computeUtf8Sha256(narrative);
    expect(digest).toBe(expected);
  });

  it('matches the pure TypeScript fallback digest across ASCII and UTF-8 inputs', async () => {
    const samples = [
      '',
      'abc',
      'Painel solto. Ação realizada.',
      'a'.repeat(130),
    ];

    for (const sample of samples) {
      const fromSubtle = await computeUtf8Sha256(sample);
      const fromFallback = sha256BytesFallback(new TextEncoder().encode(sample));
      expect(fromFallback).toBe(fromSubtle);
      expect(fromFallback).toMatch(/^[0-9a-f]{64}$/);
    }
  });
});
