# 002M Skills — 002M 画境官方 Agent Skills

English | 中文

**传一张照片，生成同款写真照。** Official Agent Skills from [002M 画境](https://002m.com) — a Chinese AI portrait prompt library (360 portrait cases, daily updates) with image generation at [gen.002m.com](https://gen.002m.com). Skills are free to install; every device gets **3 free images** to try.

| Skill | What it does |
| --- | --- |
| `skills/002m-gen/` | 002M 主页生图：按场景找写真提示词，用一张照片生成同款写真照；套图批量换脸（faceswap）；双人婚纱套系（wedding）；查额度、核销付费码 |
| `skills/002m-tryon/` | 002M 试衣间：传一张人物照片 + 一件/一套衣服（可选姿势），生成换装照 |

## 三种使用方式 / Three ways to use 002M

| 方式 | 适合谁 | 入口 |
| --- | --- | --- |
| 🌐 网页版 | 零配置尝鲜，手机打开就能画 | [002m.com](https://002m.com) 挑案例 → [gen.002m.com](https://gen.002m.com) 生成（免费 3 张） |
| 🧩 Agent Skill（本仓库） | Claude Code / Codex / Cursor / WorkBuddy 用户 | 见下方安装 |
| 💻 桌面工作台 | 高频出图、批量套图 | [002m-workbench](https://github.com/shu3971/002m-workbench/releases)（Windows / macOS） |

## Install / 安装

**一句话安装**：把本仓库地址发给你的 Agent，让它自己装：

> 帮我安装这个 Skill：https://github.com/shu3971/002m-skills

**Any agent (skills.sh CLI)**

```
npx skills add shu3971/002m-skills
```

**Claude Code (plugin marketplace)**

```
/plugin marketplace add shu3971/002m-skills
/plugin install 002m@002m-skills
```

**Manual / 手动安装**

```
git clone https://github.com/shu3971/002m-skills.git
cp -r 002m-skills/skills/002m-gen ~/.claude/skills/
cp -r 002m-skills/skills/002m-tryon ~/.claude/skills/
```

## 能做什么 / What you can do

- **同款写真**：从 360 条案例里按场景找提示词（街拍、雪夜、婚纱、机位打卡……），传你的照片，生成同款写真照，保脸。
- **套图换脸 faceswap**：一张头像 + 多张参考图，每张参考图各出一张同脸不同造型，只换脸、其余不动。
- **婚纱套系 wedding**：传两张自拍，出一整套双人婚纱照（中式喜嫁 / 西式白纱 / 韩式杂志 / 复古电影）。
- **AI 试衣 tryon**：人物照 + 衣服图（可选姿势图），一键换装。
- **额度管理**：查余额、核销付费码，失败不扣额度。

## Quota & pricing / 额度与收费

- Skills are **free to install**. 技能本身免费安装。
- Image generation runs on [gen.002m.com](https://gen.002m.com): **3 free images per device (once)**. After that, pay codes: 9 images ¥4.9 / 20 images ¥9.9 / 90 images ¥39.9; wedding set pack 24 images ¥9.9. Codes never expire and can be transferred between browsers.
- 生成走 gen.002m.com：每设备免费 3 张（一次性）；之后用付费码：9 张 ¥4.9 / 20 张 ¥9.9 / 90 张 ¥39.9，婚纱套系包 24 张 ¥9.9。永久有效、可跨浏览器转移。
- Photos are sent only when you hit Generate; the site does not store your original photos. 照片只在点生成时发送，本站不保存原照片。

## Links / 链接

- 画境主页（案例库）：https://002m.com
- 生图：https://gen.002m.com
- 试衣间：https://tryon.002m.com
- 桌面工作台：https://github.com/shu3971/002m-workbench/releases

## License

MIT — see [LICENSE](LICENSE).

---

## English

002M (002m.com) is a Chinese AI portrait prompt library: 360 portrait cases with full bilingual prompts and remix variables, updated daily. These two skills bring it into your AI agent:

- **002m-gen** — find a portrait prompt by scene and generate a portrait photo from your picture (face preserved); batch face-swap onto reference images; couple wedding photo sets.
- **002m-tryon** — AI clothing try-on: upload a photo and a garment (or a full outfit, optionally a pose) and get a dressed-up portrait.

Install with `npx skills add shu3971/002m-skills`, or in Claude Code via `/plugin marketplace add shu3971/002m-skills`. Generation is free for the first 3 images per device.

## 中文

002M 画境（002m.com）是中文 AI 人像提示词与视觉灵感库，全库 360 条人像案例、每日更新，带完整中英提示词与 Remix 变量。这两个技能把它带进你的 AI Agent：

- **002m-gen（主页生图）**——按场景找写真提示词，用一张照片生成同款写真照（保脸）；套图批量换脸；双人婚纱套系；查额度、核销付费码。
- **002m-tryon（试衣间）**——传一张人物照片和一件/一套衣服（可选姿势），生成换装照。

安装：`npx skills add shu3971/002m-skills`，或在 Claude Code 里 `/plugin marketplace add shu3971/002m-skills`，也可以直接把仓库地址发给你的 Agent 让它装。每设备免费生成 3 张。
