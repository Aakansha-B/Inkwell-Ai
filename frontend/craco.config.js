// craco.config.js
const path = require("path");

module.exports = {
  webpack: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },

    configure: (config) => {
      // Remove ANY leftover Emergent / custom plugins safely
      config.plugins = config.plugins.filter((plugin) => {
        const name = plugin?.constructor?.name || "";
        return ![
          "HotModuleReplacementPlugin",
          "WebpackHealthPlugin",
          "VisualEditsPlugin",
        ].includes(name);
      });

      // Ensure no fallback issues
      config.resolve.fallback = {
        ...config.resolve.fallback,
        fs: false,
        path: false,
        os: false,
      };

      return config;
    },
  },

  // No devServer override → this stops ws://localhost:443/ws
  devServer: {},
};
