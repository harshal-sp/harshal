-- Harshal IDE - Plugin Configuration (Full Stack)

return {
  -- Treesitter: Enhanced language support
  {
    "nvim-treesitter/nvim-treesitter",
    opts = function(_, opts)
      opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
        "python", "javascript", "typescript", "tsx", "jsx",
        "go", "rust", "lua", "bash", "json", "yaml",
        "markdown", "markdown_inline", "html", "css",
        "toml", "regex", "vim", "vimdoc",
      })
    end,
  },

  -- Mason: Extra formatters/linters (LSP servers handled by LazyVim defaults)
  {
    "williamboman/mason.nvim",
    opts = function(_, opts)
      opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
        -- Formatters
        "stylua", "black", "isort", "prettier", "shfmt",
        -- Linters
        "eslint_d", "ruff",
      })
    end,
  },

  -- Telescope: Enhanced fuzzy finder
  {
    "nvim-telescope/telescope.nvim",
    keys = {
      { "<leader>ff", "<cmd>Telescope find_files<CR>", desc = "Find Files" },
      { "<leader>fg", "<cmd>Telescope live_grep<CR>", desc = "Live Grep" },
      { "<leader>fb", "<cmd>Telescope buffers<CR>", desc = "Buffers" },
      { "<leader>fh", "<cmd>Telescope help_tags<CR>", desc = "Help Tags" },
      { "<leader>fd", "<cmd>Telescope diagnostics<CR>", desc = "Diagnostics" },
      { "<leader>fr", "<cmd>Telescope oldfiles<CR>", desc = "Recent Files" },
      { "<leader>fn", "<cmd>lua require('telescope.builtin').find_files({search_dirs={'~/harshal-notes'}})<CR>", desc = "Find Notes" },
      { "<leader>fw", "<cmd>lua require('telescope.builtin').live_grep({search_dirs={'~/harshal-notes'}})<CR>", desc = "Search Notes" },
    },
    opts = function(_, opts)
      opts.defaults = vim.tbl_extend("force", opts.defaults or {}, {
        layout_strategy = "horizontal",
        layout_config = {
          horizontal = { preview_width = 0.55 },
        },
        file_ignore_patterns = { "node_modules", ".git/", "target/" },
      })
    end,
  },

  -- Which-key: Key binding hints
  {
    "folke/which-key.nvim",
    opts = {
      spec = {
        { "<leader>n", group = "notes" },
        { "<leader>t", group = "terminal" },
        { "<leader>f", group = "find" },
        { "<leader>g", group = "git" },
        { "<leader>s", group = "search" },
        { "<leader>b", group = "buffer" },
      },
    },
  },

  -- Bufferline: Tab/buffer management
  {
    "akinsho/bufferline.nvim",
    opts = {
      options = {
        diagnostics = "nvim_lsp",
        always_show_bufferline = false,
        offsets = {
          { filetype = "neo-tree", text = "File Explorer", highlight = "Directory", separator = true },
        },
      },
    },
  },

  -- Lualine: Status line
  {
    "lualine.nvim",
    opts = function(_, opts)
      opts.sections.lualine_x = {
        {
          "diagnostics",
          symbols = { error = " ", warn = " ", info = " ", hint = " " },
        },
        "encoding",
        "fileformat",
        "filetype",
      }
    end,
  },

  -- Git signs
  {
    "lewis6991/gitsigns.nvim",
    opts = {
      signs = {
        add = { text = "│" },
        change = { text = "│" },
        delete = { text = "_" },
        topdelete = { text = "‾" },
        changedelete = { text = "~" },
      },
    },
  },

  -- Debugging (DAP)
  {
    "mfussenegger/nvim-dap",
    dependencies = {
      "rcarriga/nvim-dap-ui",
      "theHamsta/nvim-dap-virtual-text",
    },
    keys = {
      { "<leader>db", function() require("dap").toggle_breakpoint() end, desc = "Toggle Breakpoint" },
      { "<leader>dc", function() require("dap").continue() end, desc = "Continue" },
      { "<leader>do", function() require("dap").step_over() end, desc = "Step Over" },
      { "<leader>di", function() require("dap").step_into() end, desc = "Step Into" },
      { "<leader>du", function() require("dap").step_out() end, desc = "Step Out" },
      { "<leader>dr", function() require("dap").repl.toggle() end, desc = "Toggle REPL" },
      { "<leader>dl", function() require("dap").run_last() end, desc = "Run Last" },
    },
    config = function()
      local dap = require("dap")
      dap.configurations.python = {
        {
          type = "python",
          request = "launch",
          name = "Launch file",
          program = "${file}",
          pythonPath = function()
            return "/usr/bin/python"
          end,
        },
      }
      dap.configurations.go = {
        {
          type = "delve",
          request = "launch",
          name = "Launch Go",
          program = "${workspaceFolder}",
        },
      }
    end,
  },

  -- LazyGit integration
  {
    "kdheepak/lazygit.nvim",
    keys = {
      { "<leader>gg", "<cmd>LazyGit<CR>", desc = "LazyGit" },
    },
    dependencies = { "nvim-lua/plenary.nvim" },
  },

  -- File explorer
  {
    "nvim-neo-tree/neo-tree.nvim",
    keys = {
      { "<leader>e", "<cmd>Neotree toggle<CR>", desc = "Toggle Explorer" },
      { "<leader>o", "<cmd>Neotree focus<CR>", desc = "Focus Explorer" },
    },
  },
}
