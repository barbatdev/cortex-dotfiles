// Preloaded into `gentle-shell upgrade` by gs sync (NODE_OPTIONS=--import).
// gentle-shell calls api.github.com with plain fetch and no token, which hits
// the 60 requests/hour unauthenticated limit. This sends those calls through
// the authenticated gh CLI instead; every other URL uses the original fetch.
import { execFile } from "node:child_process";

const API = "https://api.github.com/";
const plainFetch = globalThis.fetch;

globalThis.fetch = async (input, init = {}) => {
	const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
	if (!url.startsWith(API)) return plainFetch(input, init);
	const args = ["api", url.slice(API.length)];
	const accept = new Headers(init.headers).get("accept");
	if (accept) args.push("-H", `Accept: ${accept}`);
	return new Promise((resolve) => {
		execFile("gh", args, { encoding: "buffer", maxBuffer: 64 << 20 }, (error, stdout, stderr) => {
			resolve(new Response(error ? stderr : stdout, { status: error ? 502 : 200 }));
		});
	});
};
