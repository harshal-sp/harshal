-- Harshal IDE - Custom Autocommands

local augroup = vim.api.nvim_create_augroup
local autocmd = vim.api.nvim_create_autocmd

augroup("HarshalIDE", { clear = true })

-- Auto-resize splits when terminal resizes
autocmd("VimResized", {
  group = "HarshalIDE",
  callback = function()
    vim.cmd("tabdo wincmd =")
  end,
})

-- Remove trailing whitespace on save
autocmd("BufWritePre", {
  group = "HarshalIDE",
  pattern = "*",
  command = "%s/\\s\\+$//e",
})

-- Highlight on yank
autocmd("TextYankPost", {
  group = "HarshalIDE",
  callback = function()
    vim.highlight.on_yank({ higroup = "IncSearch", timeout = 200 })
  end,
})

-- Auto-create directories when saving
autocmd("BufWritePre", {
  group = "HarshalIDE",
  pattern = "*",
  callback = function(event)
    if event.match:match("^%w%w+:[\\/][\\/][\\/][\\/]") then return end
    local file = vim.uv.fs_realpath(event.match) or event.match
    vim.fn.mkdir(vim.fn.fnamemodify(file, ":p:h"), "p")
  end,
})

-- Restore cursor position
autocmd("BufReadPost", {
  group = "HarshalIDE",
  callback = function(event)
    local exclude = { "gitcommit" }
    local buf = event.buf
    if vim.tbl_contains(exclude, vim.bo[buf].filetype) then return end
    local mark = vim.api.nvim_buf_get_mark(buf, '"')
    local lcount = vim.api.nvim_buf_line_count(buf)
    if mark[1] > 0 and mark[1] <= lcount then
      pcall(vim.api.nvim_win_set_cursor, 0, mark)
    end
  end,
})
