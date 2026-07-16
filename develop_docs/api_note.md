### 目录

  1. [笔记API](#-noteapi)
      * 1.1. [获取所有笔记](#-noteapi-getcategory)
      * 1.2. [获取一个单词笔记](#-noteapi-getwords)
      * 1.3. [添加一个新的笔记](#-noteapi-addcategory)
      * 1.4. [删除笔记](#-noteapi-deletecategory)
  2. [例句API](#-sentenceapi)
      * 2.1. [获取例句列表](#-sentenceapi-getsentences)

***

### 1. <a name='-noteapi'></a> 笔记API

#### 1.1. <a name='-noteapi-getcategory'></a> 获取所有笔记

1. 接口说明：
    * 请求方式：```GET```
    * 请求地址：```https://api.frdic.com/api/open/v1/studylist/notes```
    * 本接口用于获取所有笔记信息
2. 协议须知：
    | 规则 | 描述 |
    | ---- | ---- |
    | 传输方式  | HTTPS |
    | 请求方式  | GET |
    | 字符编码  | UTF-8 |
    | 响应格式  | JSON |
3. 接口调用参数：
    | 字段名 | 数据类型 | 参数类型 | 含义 | 必填 | 备注 |
    | ---- | ---- | ---- | ---- | ---- | ---- |
    | language | string | query | 语言 | True | en/fr/de/es |
    | page | number | query | 页码  | False | 从 0 开始，最小 0，最大 50 |
    | page_size | number | query | 数量  | False | 默认 100，最大 100 |
    | Authorization | string | Headers | 授权 | True | 签名 |
4. 输出结果：
    | 字段名 | 类型 | 含义 | 备注 |
    | ---- | ---- | ---- | ---- |
    | word | string | 单词 |  |
    | note | string | 笔记 |  |
    | language | string | 语言 |  |
    | add_time | string |时间  |  |
5. 示例：
    * Requset Method: ```GET```
    * Request URL：```https://api.frdic.com/api/open/v1/studylist/notes?language=en&page=0&page_size=100```
    * Response Code：```200```
    * Response Body：

        ``` json
        {
            "data": [
                {
                    "word": "& para que ocupas visas ?",
                    "note": "给予你占有（拥有）签证吗？",
                    "language": "en",
                    "add_time": "2015-05-27T16:43:28Z"
                },
                {
                    "word": "*ask",
                    "note": "<!--meta files {\"comment\":\"test\",\"font_style\":\"normal\",\"has_comment\":true,\"image_list\":[],\"text\":\"\",\"voice_list\":[]} -->test",
                    "language": "en",
                    "add_time": "2018-12-19T18:06:22Z"
                },
            ]
        }
        ```
6. 生成接口请求代码(python-request)：
  ``` json
    import requests
    url = "https://api.frdic.com/api/open/v1/studylist/notes?language=en&page=0&page_size=100"
    payload={}
    headers = {
    'User-Agent': 'Mozilla/5.0',
    'Authorization': 'xxx'
    }
    response = requests.request("GET", url, headers=headers, data=payload)
    print(response.text)
```


#### 1.2. <a name='-noteapi-getwords'></a> 获取一个单词笔记

1. 接口说明：
    * 请求方式：```GET```
    * 请求地址：```https://api.frdic.com/api/open/v1/studylist/note```
    * 本接口用于获取一个单词笔记
2. 协议须知：
    | 规则 | 描述 |
    | ---- | ---- |
    | 传输方式  | HTTPS |
    | 请求方式  | GET |
    | 字符编码  | UTF-8 |
    | 响应格式  | JSON |
3. 接口调用参数：
    | 字段名 | 数据类型 | 参数类型 | 含义 | 必填 | 备注 |
    | ---- | ---- | ---- | ---- | ---- | ---- |
    | language | string | query | 语言 | True | en/fr/de/es |
    | word | string | query | 单词 | True |  |
    | Authorization | string | Headers | 授权 | True | 签名 |
4. 输出结果：
    | 字段名 | 类型 | 含义 | 备注 |
    | ---- | ---- | ---- | ---- |
    | word | string | 单词 |  |
    | note | string | 笔记 |  |
    | language | string | 语言 |  |
    | add_time | string | 时间 |  |

5. 示例：
    * Requset Method: ```GET```
    * Request URL：```https://api.frdic.com/api/open/v1/studylist/note?language=en&word=test```
   * Response Code：```200```
    * Response Body：

        ``` json
        {
            "data": {
                "word": "test",
                "note": null,
                "language": "en",
                "add_time": "2024-11-03T20:53:43Z"
            },
            "message": ""
        }
        ```
6. 生成接口请求代码(python-request)：
  ``` json
import requests
url = "https://api.frdic.com/api/open/v1/studylist/note?language=en&word=test"
payload={}
headers = {
   'User-Agent': 'Mozilla/5.0',
   'Authorization': 'xxx'
}
response = requests.request("GET", url, headers=headers, data=payload)
print(response.text)
```

#### 1.3. <a name='-noteapi-addcategory'></a> 添加一个新的笔记

1. 接口说明：
    * 请求方式：```POST```
    * 请求地址：```https://api.frdic.com/api/open/v1/studylist/note```
    * 本接口用于添加一个新的笔记

2. 协议须知：
    | 规则 | 描述 |
    | ---- | ---- |
    | 传输方式  | HTTPS |
    | 请求方式  | POST |
    | 字符编码  | UTF-8 |
    | 响应格式  | JSON |

3. 接口调用参数：
    | 字段名 | 数据类型 | 含义 | 必填 | 备注 |
    | ---- | ---- | ---- | ---- | ---- |
    | language | string | 语言 | True | en/fr/de/es |
    | word | string | 单词 | True |  |
    | note | string | 笔记 | True |  |
    | Authorization | string | Headers | 授权 | True | 签名 |
4. 输出结果：
    | 字段名 | 类型 | 含义 | 备注 |
    | ---- | ---- | ---- | ---- |
    | message | text | 提示信息 |  |

5. 示例：
    * Requset Method: ```POST```
    * Request URL：```https://api.frdic.com/api/open/v1/studylist/note```
    * Request Body：

        ``` json
        {
        "word": "test",
        "language": "en",
        "note": "noten note 1",
        }
        ```
    * Response Code：```201```
    * Response Body：

        ``` json
        {
        "message": "成功保存笔记"
        }
        ```
6. 生成接口请求代码(python-request)：
  ``` json
import requests
import json
url = "https://api.frdic.com/api/open/v1/studylist/note"
payload = json.dumps({
   "language": "en",
   "word": "test",
   "note": "noten note 1"
})
headers = {
    'User-Agent': 'Mozilla/5.0',
   'Authorization': 'xxx',
   'Content-Type': 'application/json'
}
response = requests.request("POST", url, headers=headers, data=payload)
print(response.text)
```

#### 1.4. <a name='-noteapi-deletecategory'></a> 删除笔记

1. 接口说明：
    * 请求方式：```DELETE```
    * 请求地址：```https://api.frdic.com/api/open/v1/studylist/note```
    * 本接口用于删除笔记

2. 协议须知：
    | 规则 | 描述 |
    | ---- | ---- |
    | 传输方式  | HTTPS |
    | 请求方式  | DELETE |
    | 字符编码  | UTF-8 |
    | 响应格式  | JSON |

3. 接口调用参数：
    | 字段名 | 数据类型 | 含义 | 必填 | 备注 |
    | ---- | ---- | ---- | ---- | ---- |
    | language | string | 语言 | True | en/fr/de/es |
    | word | string | 单词 | True |  |
    | Authorization | string | Headers | 授权 | True | 签名 |
4. 输出结果：
    | 字段名 | 类型 | 含义 | 备注 |
    | ---- | ---- | ---- | ---- |
    | message | text | 提示信息 |  |

5. 示例：
    * Requset Method: ```DELETE```
    * Request URL：```https://api.frdic.com/api/open/v1/studylist/note```
    * Request Body：

        ``` json
        {
        "language": "en",
        "word": "test"
        }
        ```
    * Response Code：```201```
    * Response Body：

    ``` json
    {
    "message": "成功删除笔记"
    }
    ```
6. 生成接口请求代码(python-request)：
  ``` json
import requests
import json
url = "https://api.frdic.com/api/open/v1/studylist/note"
payload = json.dumps({
   "language": "en",
   "word": "test"
})
headers = {
   'User-Agent': 'Mozilla/5.0',
   'Authorization': 'xxx',
   'Content-Type': 'application/json'
}
response = requests.request("DELETE", url, headers=headers, data=payload)
print(response.text)
```


### 2. <a name='-sentenceapi'></a> 例句API

#### 2.1. <a name='-sentenceapi-getsentences'></a> 获取例句列表

1. 接口说明：
    * 请求方式：```GET```
    * 请求地址：```https://api.frdic.com/api/open/v1/studylist/sentences```
    * 本接口用于获取用户例句列表
2. 协议须知：
    | 规则 | 描述 |
    | ---- | ---- |
    | 传输方式  | HTTPS |
    | 请求方式  | GET |
    | 字符编码  | UTF-8 |
    | 响应格式  | JSON |
3. 接口调用参数：
    | 字段名 | 数据类型 | 参数类型 | 含义 | 必填 | 备注 |
    | ---- | ---- | ---- | ---- | ---- | ---- |
    | language | string | query | 语言 | True | en/fr/de/es |
    | page | number | query | 页码  | False | -1 表示不分页 |
    | page_size | number | query | 数量  | False | 默认 100 |
    | Authorization | string | Headers | 授权 | True | 签名 |
4. 输出结果：
    | 字段名 | 类型 | 含义 | 备注 |
    | ---- | ---- | ---- | ---- |
    | sentence | string | 例句 |  |
    | translation | string | 译文 |  |
    | note | string | 备注 |  |
    | add_time | string | 时间 |  |
5. 示例：
    * Requset Method: ```GET```
    * Request URL：```https://api.frdic.com/api/open/v1/studylist/sentences?language=en&page=0&page_size=100```
    * Response Code：```200```
    * Response Body：

        ``` json
        {
            "data": [
                {
                    "sentence": "This is a test sentence.",
                    "translation": "这是一条例句。",
                    "note": "示例备注",
                    "add_time": "2024-11-03T20:53:43Z"
                }
            ],
            "message": ""
        }
        ```
6. 生成接口请求代码(python-request)：
  ``` json
import requests
url = "https://api.frdic.com/api/open/v1/studylist/sentences?language=en&page=0&page_size=100"
payload={}
headers = {
   'User-Agent': 'Mozilla/5.0',
   'Authorization': 'xxx'
}
response = requests.request("GET", url, headers=headers, data=payload)
print(response.text)
```


