export class TextNormalizer {
  // NFC une letra + acento combinante; depois, minúsculas pt-BR.
   static normalize(text) {
      return text.normalize("NFC").toLocaleLowerCase("pt-BR");
   }
}