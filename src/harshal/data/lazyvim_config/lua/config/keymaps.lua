-- Harshal IDE - Custom Keymaps

local map = vim.keymap.set

-- Window navigation
map("n", "<C-h>", "<C-w>h", { desc = "Move to left window" })
map("n", "<C-j>", "<C-w>j", { desc = "Move to lower window" })
map("n", "<C-k>", "<C-w>k", { desc = "Move to upper window" })
map("n", "<C-l>", "<C-w>l", { desc = "Move to right window" })

-- Buffer navigation
map("n", "<S-l>", "<cmd>bnext<CR>", { desc = "Next buffer" })
map("n", "<S-h>", "<cmd>bprevious<CR>", { desc = "Previous buffer" })
map("n", "<leader>bd", "<cmd>bdelete<CR>", { desc = "Delete buffer" })

-- Terminal
map("n", "<leader>tt", "<cmd>terminal<CR>", { desc = "Open terminal" })
map("n", "<leader>tv", "<cmd>vterminal<CR>", { desc = "Open vertical terminal" })
map("t", "<Esc>", "<C-\\><C-n>", { desc = "Exit terminal mode" })

-- Better paste in visual mode
map("v", "p", '"_dP', { desc = "Paste without yanking" })

-- Clear search highlighting
map("n", "<Esc>", "<cmd>nohlsearch<CR>", { desc = "Clear search highlight" })

-- Save file
map("n", "<leader>w", "<cmd>w<CR>", { desc = "Save file" })
map("n", "<leader>W", "<cmd>wall<CR>", { desc = "Save all files" })

-- Quit
map("n", "<leader>q", "<cmd>q<CR>", { desc = "Quit" })
map("n", "<leader>Q", "<cmd>qa!<CR>", { desc = "Force quit all" })

-- Harshal Notes integration
map("n", "<leader>nn", "<cmd>lua vim.cmd('!harshal notes open')<CR>", { desc = "Open Harshal Notes (Glow)" })
map("n", "<leader>na", "<cmd>lua local input = vim.fn.input('Note: '); if input ~= '' then vim.cmd('!harshal notes add \"' .. input .. '\"') end<CR>", { desc = "Add quick note" })
