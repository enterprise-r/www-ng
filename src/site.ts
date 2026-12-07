import { execSync } from "node:child_process";

// The whole site is left out of search engines (repository variable SITE_NOINDEX).
export const siteNoindex = process.env.SITE_NOINDEX === "true";

// Stamped at the bottom of every page: when it was built, and from which commit.
const commit = execSync("git rev-parse --short HEAD", { encoding: "utf8" }).trim();
export const buildStamp = `built ${new Date().toISOString()} from ${commit}`;
