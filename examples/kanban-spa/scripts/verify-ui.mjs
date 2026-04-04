import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import process from "node:process";

const appRoot = process.cwd();
const distRoot = path.join(appRoot, "dist");
const repoRoot = path.resolve(appRoot, "..", "..");
const reportDir = path.join(appRoot, "out", "cassius2");
const cassius2Bin =
  process.env.CASSIUS2_BIN ?? path.join(repoRoot, ".venv", "bin", "cassius2");

const server = createServer(async (req, res) => {
  try {
    const reqPath = new URL(req.url ?? "/", "http://127.0.0.1").pathname;
    const normalized = reqPath === "/" ? "index.html" : reqPath.slice(1);
    const filePath = path.join(distRoot, normalized);
    const actualPath = (await exists(filePath)) ? filePath : path.join(distRoot, "index.html");
    const contents = await readFile(actualPath);
    const type = mimeType(actualPath);
    res.writeHead(200, { "content-type": type });
    res.end(contents);
  } catch (error) {
    res.writeHead(500, { "content-type": "text/plain" });
    res.end(String(error));
  }
});

server.listen(0, "127.0.0.1", () => {
  const address = server.address();
  if (!address || typeof address === "string") {
    throw new Error("Failed to start verification server.");
  }

  const url = `http://127.0.0.1:${address.port}`;
  const args = [
    "check",
    url,
    "--rules",
    path.join(appRoot, "rules", "kanban-board.yaml"),
    "--from-width",
    "390",
    "--to-width",
    "1440",
    "--step",
    "150",
    "--wait-until",
    "load",
    "--report-dir",
    reportDir
  ];

  const child = spawn(cassius2Bin, args, {
    stdio: "inherit"
  });

  child.on("exit", (code) => {
    server.close(() => {
      process.exit(code ?? 1);
    });
  });

  child.on("error", (error) => {
    server.close(() => {
      throw error;
    });
  });
});

async function exists(targetPath) {
  try {
    const info = await stat(targetPath);
    return info.isFile();
  } catch {
    return false;
  }
}

function mimeType(filePath) {
  if (filePath.endsWith(".html")) {
    return "text/html; charset=utf-8";
  }
  if (filePath.endsWith(".js")) {
    return "text/javascript; charset=utf-8";
  }
  if (filePath.endsWith(".css")) {
    return "text/css; charset=utf-8";
  }
  if (filePath.endsWith(".svg")) {
    return "image/svg+xml";
  }
  return "application/octet-stream";
}
