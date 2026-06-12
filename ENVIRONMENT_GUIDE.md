# Environment Guide

This file keeps only the current working setup for `D:\grandma-gets-it`.

## One Python Entry Point

Use this Python executable for this project:

```text
D:\grandma-gets-it\.venv\Scripts\python.exe
```

Do not switch between Conda Python, system Python, and this repo's `.venv` when running the app.

## Current Working Commands

Open PowerShell in `D:\grandma-gets-it`, then use:

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the app:

```powershell
.\.venv\Scripts\python.exe app.py
```

Check which Python is being used:

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

The expected output is:

```text
D:\grandma-gets-it\.venv\Scripts\python.exe
```

## Current API Configuration

This project should currently use the OpenBMB sponsor API only.

Set these values in `.env`:

```dotenv
OPENAI_API_KEY=your_real_openbmb_sponsor_bearer_key
OPENAI_BASE_URL=http://35.203.155.71:8002/v1
VISION_MODEL=MiniCPM-V-4.5
```

Important notes:

- `OPENAI_API_KEY` must be the OpenBMB sponsor bearer key used by the model endpoint.
- `HF_TOKEN` is not the same thing and should not be pasted into `OPENAI_API_KEY`.
- If you get `401`, first re-check the copied sponsor key and confirm you are still using port `8002`.
- A previous 401 came from copying `IlN2` as `|IN2`.

## What To Avoid

- Do not use the old HF router path for this repo.
- Do not mix old sponsor ports with the current one.
- Do not use old `MiniCPM-V-4.6` examples here.
- Do not rely on environment activation scripts as the main workflow for this machine.

Use the direct `.venv\Scripts\python.exe` commands above and the current OpenBMB sponsor settings.





可以，先把这部分给你。

**1. 现在走的是哪条链路**

现在走的是 **云端 OpenBMB sponsor API 的远程 HTTP 接入**，**不是本地端侧跑模型**。

你可以很简单地理解成：

- 你的网页前端在本地
- 你的 Python 逻辑在本地
- 但真正做截图理解的模型，在 **OpenBMB 提供的云端接口** 上
- 本地只是把图片和 prompt 发给远端 API，再接收结果

所以这不是：

- 本地下载模型
- 本地显存推理
- 本地 `transformers` / `vllm` 部署 MiniCPM-V-4.6

而是：

- `OpenAI-compatible SDK`
- `base_url=http://35.203.155.71:8003/v1`
- 远程调用 `MiniCPM-V-4.6`

------

**2. 之前犯过的错误，可以怎么总结**

你可以总结成这 5 条，已经比较像项目复盘了：

1. **最开始没有先判断清楚接入范式**
   一开始没有先确认这是“云端 sponsor API 接入”还是“本地端侧部署”，导致排障方向一度偏到本地模型、部署和环境问题上。
2. **混淆了不同平台的凭证语义**
   曾把 `HF_TOKEN` 和这个项目里真正要用的 `OPENAI_API_KEY` 混在一起，没有先确认这里需要的是 OpenBMB sponsor bearer key，而不是 Hugging Face token。
3. **沿用了历史示例配置，导致端口和模型名一度混乱**
   在切换接入方案时，混用了 HF router、旧 sponsor 端口、不同模型示例，增加了判断成本。
4. **对 401 的第一反应过早怀疑代码，而不是优先排查鉴权**
   出现 `401 Unauthorized` 时，一开始更多怀疑 SDK、路径或模型名，后来才定位到是 sponsor key 复制字符错误等更底层的配置问题。
5. **Python 运行环境一度不够收敛**
   曾在 Conda、系统 Python、项目 `.venv` 之间切换，导致问题来源一度不清楚，增加了排障复杂度。

------

**3. 最关键的技术性错误，其实是什么**

最关键、最典型的错误是：

- sponsor key 里有一段字符被抄错了

正确的一段是：

- `...TCN69IlN2...`

你们之前一度写成过：

- `...TCN69|IN2...`

也就是把：

- 小写字母 `l`

误看成了：

- 竖线 `|`

这个错误会直接导致：

- `401 Unauthorized`

所以这是一个很典型的真实项目坑：
**不是代码逻辑错，而是配置中的一个字符错误让整个链路失败。**

这个点其实很适合写在复盘里，因为它很真实，也很有工程意义。

------

**4. 如果你想写进简历/面试复盘，可以这样说**

这是一个比较适合你口头讲的版本：

> 这个项目里我踩过一个比较典型的 API 集成坑。最开始没有先界定清楚系统边界，一度把问题往本地部署和环境方向排查；后来重新回到代码和文档本身，确认项目实际是通过 OpenAI-compatible SDK 调用 OpenBMB sponsor API 的云端推理链路。之后我把排障重点收敛到三件事：统一 Python 运行入口，只保留项目 `.venv`；统一接口配置，明确唯一有效的 `base_url + model`；统一凭证语义，确认 `OPENAI_API_KEY` 指的是 sponsor bearer key 而不是 HF token。最终定位到问题根因之一是 sponsor key 中一个字符抄错，导致鉴权返回 401。这个过程让我对 API 接入、环境隔离和配置一致性有了更强的排障意识。

------

**5. 如果你想写成简历里的“项目难点/反思”一句话**

可以用这种短一点的版本：

- 识别并修复 OpenBMB sponsor API 接入中的鉴权与配置问题，完成从本地环境混乱、凭证语义混淆到稳定云端推理链路的收敛。
- 在项目排障过程中，系统梳理 API 接入方式、运行环境和凭证配置，定位并解决 key 字符误抄导致的 `401 Unauthorized` 问题。
- 通过统一 `.venv` 运行入口、接口配置和 sponsor API 凭证语义，完成 MiniCPM-V-4.6 云端调用链路的打通。

如果你愿意，下一步我可以继续帮你把这段**压缩成适合直接放进中文简历的一两条项目描述**。
