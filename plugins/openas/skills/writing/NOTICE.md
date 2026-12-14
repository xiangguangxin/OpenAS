# Humanizer sources and licenses / 来源与许可

The two OpenAS skills use independently written instructions and examples based on the methods below. 中文和英文入口都是 OpenAS 编写的适配版，示例为合成文本。

| Upstream | Methods in OpenAS | License |
| --- | --- | --- |
| [blader/humanizer v5.0.0](https://github.com/blader/humanizer/blob/a7d8ee075f06e624024beac0d4485b179a5e16ab/SKILL.md) | Reader-first English editing, voice matching, and recognizable prose patterns. | [MIT · Siqi Chen](licenses/blader-humanizer-MIT.txt) |
| [op7418/Humanizer-zh · 2026-09-23 revision](https://github.com/op7418/Humanizer-zh/blob/f4518a8eab97b8bfebc66a89d34320a89bef6930/SKILL.md) | Chinese idiom and register, preservation of uncertainty, scoped file editing. | [MIT · 歸藏](licenses/op7418-humanizer-zh-MIT.txt) |

Both adaptations use source-bound edits so that style changes preserve the draft's evidence and level of certainty. English Humanizer's option to add independently known facts is outside this editing workflow. The Chinese upstream's Claude-specific tool declarations are replaced by the OpenAS host's current tools and permissions. The examples and checklists are bundled as Markdown and need no upstream installation or runtime dependency.

The pinned revisions, file fingerprints and local method mappings are in [FUSION_SOURCES.json](FUSION_SOURCES.json). The upstream credits and research references appear in the pinned source files.
