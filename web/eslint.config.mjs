import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    rules: {
      // Pages link with plain <a> on purpose. next/link fetches the next page's RSC payload, and the
      // Content-Security-Policy keeps connect-src 'none' so the audit provably cannot send anything.
      '@next/next/no-html-link-for-pages': 'off',
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    ".checks/**",
  ]),
]);

export default eslintConfig;
