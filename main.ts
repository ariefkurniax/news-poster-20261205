// Entry point for the make.fun news-image bounty.
//
// The poster itself is rendered ahead of time by draw.py and committed as
// entry.png next to this file. At run time all this program has to do is
// place that image where the harness expects it, after a quick sanity
// check against the gate limits (PNG/JPEG, <= 1 MiB, <= 1024x1024).
// Node standard library only; no network access.

import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_BYTES = 1_048_576;
const MAX_SIDE = 1024;

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
const target = join(outDir, "entry.png");

function warn(message: string): void {
  process.stderr.write(`warning: ${message}\n`);
}

// Read just enough of the file to identify the format and pixel size.
function inspect(path: string): { kind: string; width: number; height: number } {
  const buf = readFileSync(path);
  const isPng =
    buf.length >= 24 &&
    buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47;
  if (isPng) {
    return { kind: "PNG", width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  }
  const isJpeg = buf.length >= 4 && buf[0] === 0xff && buf[1] === 0xd8;
  if (isJpeg) {
    // Walk JPEG segments looking for a start-of-frame marker (0xC0/0xC2).
    let off = 2;
    while (off + 9 < buf.length) {
      if (buf[off] !== 0xff) break;
      const marker = buf[off + 1];
      const segLen = buf.readUInt16BE(off + 2);
      if (marker === 0xc0 || marker === 0xc2) {
        return {
          kind: "JPEG",
          height: buf.readUInt16BE(off + 5),
          width: buf.readUInt16BE(off + 7),
        };
      }
      off += 2 + segLen;
    }
    return { kind: "JPEG", width: 0, height: 0 };
  }
  return { kind: "unknown", width: 0, height: 0 };
}

if (!existsSync(source)) {
  process.stderr.write(`error: entry.png not found next to main.ts (${source})\n`);
  process.exit(1);
}

const { size } = statSync(source);
if (size > MAX_BYTES) {
  warn(`entry.png is ${size} bytes, over the ${MAX_BYTES}-byte gate limit`);
}

const info = inspect(source);
if (info.kind !== "PNG" && info.kind !== "JPEG") {
  warn("entry.png is neither PNG nor JPEG");
} else if (info.width > MAX_SIDE || info.height > MAX_SIDE) {
  warn(`entry.png is ${info.width}x${info.height}, over the ${MAX_SIDE}px gate limit`);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(source, target);
process.stdout.write(`wrote ${target} (${size} bytes, ${info.kind} ${info.width}x${info.height})\n`);
