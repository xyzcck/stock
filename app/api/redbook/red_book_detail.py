import requests

url = "https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id=6854f70700000000220310c0&cursor=&top_comment_id=&image_formats=jpg,webp,avif&xsec_token=ABnWxkhSTc8CZs-rqci_kTHciZwZUFDphmt1NDwQCc-qs%3D"
payload = {}
headers = {
  'accept': 'application/json, text/plain, */*',
  'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
  'origin': 'https://www.xiaohongshu.com',
  'priority': 'u=1, i',
  'referer': 'https://www.xiaohongshu.com/',
  'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138", "Microsoft Edge";v="138"',
  'sec-ch-ua-mobile': '?0',
  'sec-ch-ua-platform': '"Windows"',
  'sec-fetch-dest': 'empty',
  'sec-fetch-mode': 'cors',
  'sec-fetch-site': 'same-site',
  'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0',
  'x-b3-traceid': '9ac6cd6a1e4748b4',
  'x-s': 'XYS_2UQhPsHCH0c1PjhlHjIj2erjwjQhyoPTqBPT49pjHjIj2eHjwjQgynEDJ74AHjIj2ePjwjQTJdPIP/ZlgMrU4SmH4rYhJAmEcfcIz9zh/FQa2nE+ndSM/rTSzLEjLp+78/YSL/bSP9Qdy9VUyBz9Pr4P4SZhwgm8qrQSGAY6+M4w8BzznnpH/dilpBSF+LMdaAWUaFHhzM4NyprA+9Sxt7pD/bk/LdpB2pb+4o4snLkeLrGhN9YiP0ptabQEcFQG+auF4AbfqBQV89bjP9IFwnMsJnQSJDSB8FHM4rihwrY3+FVhJbPEHjIj2ecjwjHjKc==',
  'x-s-common': '2UQAPsHC+aIjqArjwjHjNsQhPsHCH0rjNsQhPaHCH0c1PjhlHjIj2eHjwjQgynEDJ74AHjIj2ePjwjQhyoPTqBPT49pjHjIj2ecjwjHFN0qUN0ZjNsQh+aHCH0rE+AZIP/qF+0HFGdY1GADIJgQEydbEJoG9J7b6G7HA+0QfJBYD4gbT+/ZIPeZUPAZAPeLjNsQh+jHCHjHVHdW7H0ijHjIj2eWjwjQQPAYUaBzdq9k6qB4Q4fpA8b878FSet9RQzLlTcSiM8/+n4MYP8F8LagY/P9Ql4FpUzfpS2BcI8nT1GFbC/L88JdbFyrSiafpr8DMra7pFLDDAa7+8J7QgabmFz7Qjp0mcwp4fanD68p40+fp8qgzELLbILrDA+9p3JpH9LLI3+LSk+d+DJfpSL98lnLYl49IUqgcMc0mrcDShtMmozBD6qM8FyFSh8o+h4g4U+obFyLSi4nbQz/+SPFlnPrDApSzQcA4SPopFJeQmzBMA/o8Szb+NqM+c4ApQzg8Ayp8FaDRl4AYs4g4fLomD8pzBpFRQ2ezLanSM+Skc47Qc4gcMag8VGLlj87PAqgzhagYSqAbn4FYQy7pTanTQ2npx87+8NM4L89L78p+l4BL6ze4AzB+IygmS8Bp8qDzFaLP98Lzn4AQQzLEAL7bFJBEVL7pwyS8Fag868nTl4e+0n04ApfuF8FSbL7SQyrpl/DQl4LShyBEl20YdanTQ8fRl49TQc7bga0qAq9zV/9pnLoqAag8m8/mf89pDPBloanDMqA++y9GU4gzmanSNq9SD4fp3nDESpbmF+BEm/9pgLo4bag83N9P6+npDLo4bqrH6qM+n49QQPFMUagYb+LlM474Yqgq3qfp3ybkm/fLl/LESPbm7yDS98g+3zBRSL7QM/LSk/fpg/emA2Bzi+LSkad+hLoqEanYawLkc4Fkc4gzgagGA8/bn4ebQyLEAPgb7+LSiN7+8qgz/z7b72nMl4FzQ4DS3aL+I4rRx/pPFJ04AnpmFpDSkLdkQye+ApMm7a94Q2dQ0JDEAnppT4LSkyrlo4gzCqdpFJrS94fLAqgzp/7mN8nS0/d+kagkSanYtqA86+d+L4gzANM87qLDAcnpgLo4ianTd8/8ALfMQ2BpAng+tqM4l4FzQ4jRSyS8FwLYpG7mQynlyagYS8nSTa7PlaaRApAmt8n8n4M8QyMQBa/+ny7mc4FQQ2BSNaLpN8nTI+bGUqFTA8db7tUHVHdWEH0iTP/WI+0HMweZM+UIj2erIH0iA+aIj2erlH0ijJfRUJnbVHdF=',
  'x-t': '1753263232985',
  'x-xray-traceid': 'cc1b50ebe24c3d6bd374b784bf98e41f',
  'Cookie': 'gid=yjKfqj0iY2MdyjKfqj0dWkujiJixCqjK7DWMF6ACq1T2C228A90WEY888J2jJy28SdyS482W; abRequestId=a50d8176-4d34-577f-b323-b5913bd2217b; a1=19700174624bxnc90mryjqylv6oqocr362flhduqm50000230305; webId=da810ad52318dc7cfb4e803325beaba4; acw_tc=0ad5886d17532619876028896ee4fd56f8fd666142109370496d0e3a35fba1; websectiga=cf46039d1971c7b9a650d87269f31ac8fe3bf71d61ebf9d9a0a87efb414b816c; sec_poison_id=2289beed-d0f5-4aaa-9446-3e3fe511bae3; web_session=030037af0278ab7764ce5deaf82f4a70caf3e6; webBuild=4.72.0; xsecappid=xhs-pc-web; loadts=1753263232352'
}
response = requests.request("GET", url, headers=headers, data=payload)
print(response.json())
