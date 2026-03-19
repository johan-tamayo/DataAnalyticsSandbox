const path = require("path");

module.exports = {
  // Backend Python files - run Black formatter and Ruff linter
  "backend/**/*.py": (filenames) => {
    // Use absolute paths for Windows compatibility
    const files = filenames.map((f) => `"${f}"`).join(" ");

    // Use Poetry to run Black and Ruff
    return [
      `poetry -C backend run black ${files}`,
      `poetry -C backend run ruff check --fix ${files}`,
    ];
  },

  // Frontend TypeScript/JavaScript files - run Prettier and ESLint
  "frontend/**/*.{ts,tsx,js,jsx}": (filenames) => {
    const fs = require("fs");
    const files = filenames.map((f) => `"${f}"`).join(" ");
    const commands = [];

    // Only add prettier if it's installed in frontend/node_modules
    if (fs.existsSync("frontend/node_modules/prettier")) {
      commands.push(`npx --prefix frontend prettier --write ${files}`);
    }

    // Only add eslint if it's installed in frontend/node_modules
    if (fs.existsSync("frontend/node_modules/eslint")) {
      commands.push(
        `npx --prefix frontend eslint --config frontend/eslint.config.mjs --fix ${files}`
      );
    }

    // If no commands, return a no-op
    return commands.length > 0
      ? commands
      : 'echo "Frontend linters not installed - run npm install in frontend directory"';
  },

  // Frontend config and style files - run Prettier only if available
  "frontend/**/*.{json,css,md}": (filenames) => {
    const files = filenames.map((f) => `"${f}"`).join(" ");

    try {
      require.resolve("prettier", { paths: ["./frontend"] });
      return `npx prettier --write ${files}`;
    } catch (e) {
      // Prettier not installed, skip
      return 'echo "Prettier not installed, skipping..."';
    }
  },
};
