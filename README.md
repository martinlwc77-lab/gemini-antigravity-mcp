# gemini-antigravity-mcp

这是社区开源连接器，不是 Google、Gemini 或 Antigravity 的官方 MCP。评论区常有人搜「官方 MCP」；官方并未提供，本仓库是社区替代，请自行评估后使用。

A community open-source connector that lets Gemini Desktop (Task mode) call the local Antigravity CLI (`agy`) through a stdio MCP server. **Not** an official Google / Gemini / Antigravity product.

第一版只做一件事：在 Mac 上打开本 README，按步骤登记到 Gemini 桌面端，即可在「任务」模式里检查 `agy` 并把一句话任务交给它。无需 pip、无需 npm，使用系统自带的 `/usr/bin/python3`。不含开机自启。

## 你需要先有什么

- 一台 Mac，已安装 Gemini 桌面端
- 已自行安装 Antigravity 及其独立版 CLI（`agy`），并在「终端」里完成过一次登录。请按 Antigravity 官方文档安装独立版 CLI；本文不提供安装链接，以免过时。不要只用 Antigravity.app 图形界面，任务调度需要独立的 `agy` 命令。
- 将本仓库放到你自己选择的目录。下面以 `$HOME/gemini-antigravity-mcp` 为例。**请不要放在「下载」文件夹**（部分 macOS 版本对这里的自动访问更严）。

在终端确认 `agy`：

```bash
~/.local/bin/agy --version || which agy
```

若提示需要登录，按终端说明在浏览器完成一次授权。2026-12-03 在一台测试机器上，独立版常见位置为 `~/.local/bin/agy`，当时 `agy --version` 为 `1.5.22`；你本机的路径和版本以实际为准。

## 安装到 Gemini 桌面端

登记时「命令」栏需要**绝对路径**（该输入框不会展开 `$HOME`）。先在终端执行 `echo $HOME`，再把用户名目录拼进去。

仓库发布后，可以用：

```bash
git clone https://github.com/martinlwc77-lab/gemini-antigravity-mcp.git "$HOME/gemini-antigravity-mcp"
```

也可以下载 ZIP，解压到 `$HOME/gemini-antigravity-mcp`。

然后在 Gemini 桌面端添加本地 MCP（界面文案以 **2026-12-03 Gemini 桌面端实测** 为准，版本不同可能略有出入）：

1. 打开 **设置 → 自定义的关联应用**，页签选 **本地 MCP**（旁边可能还有 Cloud MCP）。
2. 添加自定义应用，按下面填写。
3. 添加成功后，它会出现在 **自定义 → 关联应用 → 自定义应用**。

填写字段：

- **Name**：`gemini-antigravity-mcp`
- **说明**：可留空
- **命令**：必须写成**一行**（见下方「坑 1」）
- **Allow full file access**：不要勾选（见「坑 2」）

命令栏请复制后，把 `<你的用户名>` 换成自己的短用户名：

```text
/usr/bin/python3 /Users/<你的用户名>/gemini-antigravity-mcp/gemini_antigravity_mcp.py
```

### 两个实测坑（2026-12-03）

**坑 1：命令栏须合写一行。** 当前桌面端本地 MCP 弹窗**没有单独的「参数」框**。不要拆成「命令 = `/usr/bin/python3`、参数 = 脚本路径」。必须把解释器和脚本写在同一行，否则可能添加失败或无法启动。

**坑 2：必须切到「任务」模式。** 普通对话不会加载本地 MCP。保存配置后，请新开或切换到「任务」模式再调用。

另外：请不要勾选 **Allow full file access**。改为 **设置 → 任务 → 关联的文件夹 → 添加文件夹**，只添加 MCP 所在目录（本例为 `/Users/<你的用户名>/gemini-antigravity-mcp`）。如果调用 `ask_antigravity` 时要指定项目工作目录，把那个文件夹也加进去即可，不必开放全盘访问。

### 验收

在「任务」模式中对 Gemini 说：

> 调用 `gemini-antigravity-mcp` 的 `check_antigravity_env` 检查环境。

通过后，再用 `ask_antigravity` 发一句简短测试，例如请它回复「MCP 连通成功」。

## 这两个工具做什么

| 工具 | 作用 |
| --- | --- |
| `check_antigravity_env` | 只读检查本机是否装了 Antigravity.app 以及独立版 `agy`，并返回版本。不读取密钥或登录态文件。 |
| `ask_antigravity` | 把一句任务交给本机 `agy -p`，把结果返回给 Gemini。必填 `prompt`；可选 `workspace_dir`、`timeout_seconds`（10–600，默认 300）。 |

本连接器不访问网络，不读写你的业务文件（若你指定了 `workspace_dir`，只会让 `agy` 在该目录下运行）。它也不会开机自启。

## 安全说明

- 默认不要开启完全文件访问；只关联 MCP 目录，以及你明确要交给 `agy` 的项目目录。
- 登录只在你自己的终端里完成。不要在提示词里写入密钥或他人隐私。
- 更完整的权利声明见 [NOTICE.md](NOTICE.md)。

## 许可证

[MIT](LICENSE)。
