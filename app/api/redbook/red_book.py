# -*- coding: utf-8 -*-
# @Author     : yangkang
import requests
import sys,os
import pandas as pd
from app.common import utils
from app.common.logger import logger
class RedBook():
    def __init__(self):
        self.output_file = r"D:\redbook.xlsx"  # 定义输出文件名
        self.headers = {
                "content-type": "application/json;charset=UTF-8",
                # "cookie":"abRequestId=a50d8176-4d34-577f-b323-b5913bd2217b; a1=19700174624bxnc90mryjqylv6oqocr362flhduqm50000230305; webId=da810ad52318dc7cfb4e803325beaba4; webBuild=4.72.0; acw_tc=0ad59b5317519687530455052e9ee12f00e8e5b02e0be1abb148296de4a613; websectiga=a9bdcaed0af874f3a1431e94fbea410e8f738542fbb02df1e8e30c29ef3d91ac; sec_poison_id=e46f1d07-f120-4092-8957-4aea3f365e6a; web_session=030037af0278ab7764cebdad142f4aa6777564; loadts=1751968757072; unread={%22ub%22:%226860847b00000000150229a3%22%2C%22ue%22:%22686665c70000000022033d21%22%2C%22uc%22:29}",
                "cookie": "abRequestId=6a2784dc-2b85-5a98-9867-637fc2b12ea6; webBuild=5.0.5; xsecappid=xhs-pc-web; a1=19b0737bbc4r8xv598en2c723d26f30x5eroydu3i50000883846; webId=49b66c99c20a46e24dbf00f46fb40089; acw_tc=0a0bb3c317653526527396990e8d93d647fa4dc424c771ace86cc4429b24e1; gid=yjD8WqWSDD2WyjD8WqWDDdf7S4FYCh2jYdIJFq3SWJqfJl28Kiq8Cv888YYqY4K8i0SyKKY2; web_session=040069b35e9103d41241846c0c3b4b8cc47d89; loadts=1765352878920; unread={%22ub%22:%2269299871000000000d038b1d%22%2C%22ue%22:%226934251a000000001e03a686%22%2C%22uc%22:28}; websectiga=6169c1e84f393779a5f7de7303038f3b47a78e47be716e7bec57ccce17d45f99; sec_poison_id=1ddb0665-ce4f-4c7d-955b-a8880e354722",
            }

    def get_path_by_sys(self):
        """根据当前系统   设置默认目录"""
        try:
            host_os = utils.get_host_os()
            self.output_file = r"D:\redbook.xlsx"  # 定义输出文件名
            if host_os == 'Linux':
                logger.info("当前系统为Linux")
                self.output_file = r"/opt/project/stock/sto/data/redbook/redbook.xlsx"  # 定义输出文件名
        except Exception as e:
            logger.error(str(e))
            logger.error("当前系统不支持")

    def getContentByKeyword(self, keyword):
        try:
            url = f"https://edith.xiaohongshu.com/api/sns/web/v1/search/notes"
            # 临时存储原始数据
            temp_notes_data = []

            for i in range(1, 25):
                data = {
                    "keyword": keyword,
                    "page": i,
                    "page_size": 20,
                    "search_id": "2esyf6lem0wo24pnhpv9h",
                    "sort": "general",
                    "note_type": 0,
                    "ext_flags": [],
                    "geo": "",
                    "image_formats": [
                        "jpg",
                        "webp",
                        "avif"
                    ]
                }
                res = requests.post(url, json=data, headers=self.headers)
                # 自动检测编码
                res.encoding = 'utf-8'
                # print(res.text)
                print(res.text.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding))

                # 解析JSON数据
                json_data = res.json()
                # print(json_data)
                if json_data['success'] == True:
                    for item in json_data.get('data', {}).get('items', []):
                        note = item.get('note_card', {})
                        if note.get('display_title', '') == "":
                            continue

                        # 只收集基本信息，暂不获取评论
                        temp_notes_data.append({
                            'id': item.get('id', ''),
                            'xsec_token': item.get('xsec_token', ''),
                            '标题': note.get('display_title', ''),
                            '内容链接': f"https://www.xiaohongshu.com/explore/{item.get('id', '')}?xsec_token={item.get('xsec_token', '')}&xsec_source=pc_search&source=web_explore_feed",
                            '图片列表': note.get('image_list', {})[0].get('info_list', '') if note.get(
                                'image_list') else '',
                            '点赞数': note.get('interact_info', {}).get('liked_count', 0),
                            '用户昵称': note.get('user', {}).get('nickname', ''),
                            '发布时间': note.get('corner_tag_info', {})[0].get('text', '') if note.get(
                                'corner_tag_info') else '',
                            '评论列表': ''  # 先留空
                        })
                else:
                    logger.error("请求失败")
                    break

                # 根据点赞数倒序排序（确保点赞数是数字）
                temp_notes_data = sorted(temp_notes_data, key=lambda x: int(x['点赞数']), reverse=True)

                # 只对前10条数据获取评论
                notes_data = []
                for idx, note in enumerate(temp_notes_data):
                    if idx < 10:  # 前10条
                        comments_url = f"https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id={note['id']}&cursor=&top_comment_id=&image_formats=jpg,webp,avif&xsec_token={note['xsec_token']}"
                        note['评论列表'] = self.getNoteDetail(comments_url)
                    else:  # 其他数据
                        note['评论列表'] = '--'  # 标记为未获取

                    notes_data.append(note)
            #
            # # 根据点赞数（转换为整数后）倒序排序
            # notes_data = sorted(notes_data, key=lambda x: int(x['点赞数']), reverse=True)

            # 保存到Excel逻辑修改
            sheet_name = keyword[:31]
            if os.path.exists(self.output_file):
                # 读取现有Excel的所有sheet名称
                with pd.ExcelFile(self.output_file) as reader:
                    existing_sheets = reader.sheet_names

                # 判断sheet是否存在
                if sheet_name in existing_sheets:
                    # 覆盖现有sheet
                    with pd.ExcelWriter(self.output_file, engine='openpyxl', mode='a',
                                        if_sheet_exists='replace') as writer:
                        df = pd.DataFrame(notes_data)  # 新增这行
                        df.to_excel(writer, index=False, sheet_name=sheet_name)
                else:
                    # 追加新sheet
                    with pd.ExcelWriter(self.output_file, engine='openpyxl', mode='a') as writer:
                        df = pd.DataFrame(notes_data)  # 新增这行
                        df.to_excel(writer, index=False, sheet_name=sheet_name)
            else:
                # 新建文件
                df = pd.DataFrame(notes_data)  # 新增这行
                df.to_excel(self.output_file, index=False, engine='openpyxl', sheet_name=sheet_name)

            print(f"数据已保存到 {self.output_file}")
            return notes_data
        except Exception as e:
            print(e)

    def getNoteDetail(self,comments_url):
        """获取笔记详情"""
        try:
            # url = "https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id=6817446f000000002300feb1&cursor=&top_comment_id=&image_formats=jpg,webp,avif&xsec_token=ABLqGkEMXN-vnr97LaAmpXRCD8Ogk1TXne4NLAYRh8UUk%3D"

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
            # 提取详情数据
            notes_data = []
            res = requests.request("GET", comments_url, headers=headers, data=payload)
            # 自动检测编码
            res.encoding = 'utf-8'
            # print(res.text)
            print(res.text.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding))

            # 解析JSON数据
            json_data = res.json()

            if json_data['success'] == True:
                # 将json_data中的comments列表中的每个content提取出来，依次拼接到comments变量中，每个评论之间用换行符隔开
                # 在 if json_data['success'] == True: 条件判断后添加以下代码
                # 如果json_data['data'] 不是空字典
                if json_data['success'] and json_data['data']:
                    comments = '\n'.join(
                        f"{i}. {comment['content']}"  # 添加序号前缀
                        for i, comment in enumerate(
                            json_data.get('data', {}).get('comments', []),
                            1  # 从1开始计数
                        )
                        if 'content' in comment
                    )
                    return comments
                else:
                    return "--"
            else:
                logger.error("请求失败")
            return ""
        except Exception as e:
            print(e)

    def sendMail(self):
        try:
            mail_data = {
                "sender": "akaliyk@163.com",
                # "recivers": ENV_INFO["mails"]["mailto_list"],
                "recivers": ['964497701@qq.com','3100363830@qq.com'],
                "subject": "小红书内容爬取",
                "mainText": f"附件是小红书内容爬取的内容文件",
                "attachments": [
                    {
                        "file_addr": f"{self.output_file}",
                        "file_name": f"redbook.xlsx",
                    }
                ]
            }
            result = utils.common_sendMail_linux(mail_data)
            logger.info("第六步：发送邮件,结果："+str(result))
        except Exception as e:
            print(e)

    def generateExcel(self, keywords):
        ''' 根据关键词 去小红书爬取信息  存入Excel中'''
        try:
            self.get_path_by_sys()

            keywordslist = keywords.split(",")
            for keyword in keywordslist:
                self.getContentByKeyword(keyword)
            # 发送邮件
            self.sendMail()
            return 'success'
        except Exception as e:
            print(e)
            return []

    def test(self):
        keyword = "软件测试"
        self.getContentByKeyword(keyword)
        # keyword = "全职妈妈"
        # self.getContentByKeyword(keyword)

        # self.getNoteDetail()

        # keyword = input("请输入搜索关键词：")
        # notes_data = self.generateExcel(keyword)
        # # keywords = ['全职妈妈','全职妈妈带娃','家庭主妇','当代宝妈','职场妈妈','母婴博主','带娃日记']
        # # for keyword in keywords:
        # #     notes_data = self.getContentByKeyword(keyword)
        # # # self.getContentDetail(notes_data)

if __name__ == '__main__':
    red_book = RedBook()
    red_book.test()
