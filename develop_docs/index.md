-   ## 目录

    -   1.[入门指南](#-begining)
    -   2.[使用授权](#-use-authorization)
    -   3.[MCP 文档](#-mcp-doc)
    -   4.[API 调用文档](#-api-doc)
    -   5.[支持语言](#-support-lanuage)
    -   6.[响应代码](#-response-code)
    -   7.[流量限制](#-requset-limit)

---

-   ### 1. <a name='-begining'></a> 入门指南

    我们提供了一些开放 API，来提供给有开发能力的第三方使用者对软件功能进行扩充。这些开放 API 使用了统一的调用规范，使用时请按照以下步骤进行操作：

    -   第 1 步：获取个人授权信息。
    -   第 2 步：[参考 API 的说明](#-api-doc)，准备数据，添加授权信息，发送请求。
    -   第 3 步：接收请求返回的数据（JSON 格式），解析数据。
    -   如无特殊声明，接口的输入参数和输出数据编码全部统一为 UTF-8。

---

-   ### 2. <a name='-use-authorization'></a> 使用授权

    -   授权信息用于识别用户的身份
    -   请求 API 时需要将授权信息添加到 Header 的 Authorization
    -   使用MCP客户端时，还需要添加对应语言到 Header 的 language

---
-   ### 3. <a name='-mcp-doc'></a> MCP 文档（支持OpenClaw等大模型Agent调用）
    -   参考配置：

        ```json
        {
          "eudic_mcp": {
            "type": "http",
            "url": "https://api.frdic.com/{language}/mcp",
            "headers": {
              "Authorization": "API的授权信息"
            }
          }
        }
        ```

    -   [MCP 生词本工具](./doc_mcp_study)
        说明：MCP 工具的生词本相关接口说明。

    -   [MCP 笔记工具](./doc_mcp_note)
        说明：MCP 工具的笔记相关接口说明。

    -   Openclaw Skill地址：https://clawhub.ai/lulu-trans/eudic-openapi-skills  
        可以直接让OpenClaw帮你安装：
        ```
        安装这个skill https://clawhub.ai/lulu-trans/eudic-openapi-skills
        ```

---

-   ### 4. <a name='-api-doc'></a> API 调用文档

    -   [语音打分 API](./doc_api_voice)
        说明：可以实现对口语发音质量进行评价打分，精确到单词级别。目前支持英语、法语、德语、西班牙语四个语种。

    -   [个人生词本操作 API](./doc_api_study)
        说明： 可以对用户个人生词本进行添加、修改等操作。

    -   [多语种文字识别 API](mailto:help@eudic.net) 暂未开放，如需使用，请邮件 help@eudic.net 申请开通

    -   [笔记操作 API](./doc_api_note)
    说明： 可以对用户个人笔记进行添加、修改等操作。

---

-   ### 5. <a name='-support-lanuage'></a> 支持语言

    -   请求 API 时，会用到的 language 参数
        | 语言 | language |
        | --- | --- |
        | 英语 | en |
        | 法语 | fr |
        | 德语 | de |
        | 西语 | es |

---

-   ### 6. <a name='-response-code'></a> 响应代码

    -   请求 API 时，提示和错误信息会固定在 message 字段中返回
        | Response Code | 含义 |
        | --- | --- |
        | 200 | 成功，用于 Get 访问 |
        | 201 | 创建或修改成功，用于 Post，Put，Patch 访问 |
        | 204 | 删除成功，用于 Delete 访问,不会有返回信息 |
        | 400 | 参数存在错误，错误信息在 message 中返回 |
        | 401 | 授权认证未通过，可能访问时没有携带正确的授权信息，或授权已过期 |
        | 403 | 访问过于频繁，禁止访问 |

---

-   ### 7. <a name='-requset-limit'></a> 流量限制

    -   请求 API 时，请控制访问次数，超过限制会禁止访问一段时间
        | 周期（分钟） | 限制次数（次） | 封停时间（小时） |
        | --- | --- | --- |
        | 1 | 30 | 1 |
        | 30 | 500 | 24 |

---
