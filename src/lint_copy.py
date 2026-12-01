"""Check the website copy against the writing rules.  Run after a build: npm run lint:copy

Rules (from the stop-slop checklist): no em dashes, no -ly adverbs or filler words, no sentence
that opens with a question word, and no "not X, but Y" contrasts.
Strings the client supplied word for word are skipped.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# supplied by the client, kept as written
CLIENT = [
    "This design can be fully customised with your firm's branding, SRA badge, and content within 7 days.",
    "Full Price Transparency – No Hidden Legal Fees",
    "Your information is strictly confidential and protected under UK GDPR.",
    "is authorised and regulated by the Solicitors Regulation Authority",
    "Trusted Legal Expertise Tailored to Protect Your Rights & Future",
    "Clear Fixed-Fee Options", "Dedicated Senior Solicitor", "Fast Response Within 24 Hours", "100% Confidential",
    "Why choose us", "Reject Non-Essential", "Non-Essential", "Strictly necessary",
]
NOT_ADVERBS = {"only", "family", "reply", "apply", "supply", "early", "monthly", "weekly", "daily", "yearly", "july",
               "italy", "hourly", "rely", "likely", "assembly", "comply", "multiply", "anomaly", "elderly", "friendly"}
FILLER = r"\b(really|just|literally|genuinely|honestly|simply|actually|truly|very|seamless\w*|robust|leverage|elevate|empower|unlock|delve|tailor-made|cutting-edge|world-class|hassle-free|peace of mind|journey)\b"


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.chunks, self.buf = 0, [], []

    def flush(self):
        text = " ".join("".join(self.buf).split(" ")).strip()
        if text:
            self.chunks.append(text)
        self.buf = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg"):
            self.skip += 1
        if tag not in ("b", "span", "a", "strong", "em", "small"):
            self.flush()
        for k, v in attrs:
            if v and (k in ("aria-label", "alt", "placeholder") or (k == "content" and " " in v)):
                if k == "content" and "width=device-width" in v:
                    continue
                self.chunks.append(v)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg"):
            self.skip -= 1
        if tag not in ("b", "span", "a", "strong", "em", "small"):
            self.flush()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data.replace("\n", " "))


def js_strings(path):
    """Sentences written inside the scripts (anything quoted that has two or more spaces)."""
    code = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    found = re.findall(r"'((?:[^'\\\n]|\\.)*)'|`((?:[^`\\]|\\.)*)`", code)
    out = []
    for a, b in found:
        s = a or b
        if s.count(" ") >= 2 and not re.search(r"[<>{}=\[\]#]|\$\{[^}]*\(", s):
            out.append(s)
    return out


def check(text):
    for c in CLIENT:
        text = text.replace(c, " ")
    problems = []
    if "—" in text or " – " in text:
        problems.append("dash")
    for w in re.findall(r"\b[A-Za-z]+ly\b", text):
        if w.lower() not in NOT_ADVERBS:
            problems.append(f"adverb: {w}")
    for w in re.findall(FILLER, text, flags=re.I):
        problems.append(f"filler: {w}")
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if re.match(r"\W*(what|when|where|which|who|whom|whose|why|how)\b", sentence, flags=re.I):
            problems.append(f"question-word opener: {sentence[:50]}")
    if re.search(r"\bnot (?:just |only )?[^.?!]{1,60}\bbut\b|\bisn['’]t [^.]{1,60}\. It['’]s\b", text, flags=re.I):
        problems.append("contrast: not X, but Y")
    return problems


def main():
    page = ROOT / "public" / "index.html"
    if not page.exists():
        sys.exit("Run npm run build first.")
    parser = Text()
    parser.feed(page.read_text(encoding="utf-8"))
    parser.flush()
    chunks = [("page", c) for c in parser.chunks]
    chunks += [("app.js", s) for s in js_strings(ROOT / "src" / "app.js")]
    bad = 0
    for where, text in dict.fromkeys(chunks):
        for p in check(text):
            bad += 1
            print(f"{where}: {p}\n    {text[:160]}")
    print(f"checked {len(chunks)} pieces of copy, {bad} problem(s)")
    sys.exit(1 if bad else 0)


main()
