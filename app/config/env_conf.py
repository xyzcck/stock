# -*- coding: utf-8 -*-
# 环境基础信息

import os.path
import sys,random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

ENV_INFO = {
    "outerMarket":{
        "qadevelopmentUrl":"http://qadevelopment.dangdang.com"
    },
    "ddUser":{
        "username":"yangkangjs",
        "password":"Yk220501",
    },
    "mails":{
        "sender":"akaliyk@163.com",             # 发件人邮箱账号
        "password":"YQZNFIECKHGJVHPF",          # 发件人邮箱密码(当时申请smtp给的口令)邮箱授权码，非登陆密码
        "reciver":"swallow_jy@163.com",    # 收件人邮箱账号
        "mailto_list":['964497701@qq.com','1226422792@qq.com','122545657@qq.com','f_fengpeng@163.com'] , # 群发邮箱地址
        "smtp_server":"smtp.163.com",           #smtp服务器  --163
    },
    "dfcf":{
        "url_2his":"http://push2his.eastmoney.com",
        "url":"http://push2.eastmoney.com"
    },
    "KF": {
        "SSO_URL": "http://ssob.dangdang.com",
        "domainname": "http://test.kf.dangdang.com",
        "users": {
            "default": {
                "username": "yangkangjs",
                "password": "Yk211101",
            },
        },
        "ENV_IM": {
            "domainname": "http://10.255.242.225:8080",
            "websocket": "ws://10.255.242.222:9600"
        },
        "db_info": {
            "host": "10.255.254.225",
            "port": 3307,
            "username": "writeuser",
            "password": "ddbackend"
        }

    },
    "IM": {
        "LOGIN_USER": {
            # 自营店铺，客服：test001
            "test001": {
                # "cn_name": "",
                # "companyId": 1,
                "username": "test001",
                "password": "pressure",
                "companyCode": "0",
                "loginStatus": "1",
                "shopType": "2",
            },
            # 招商店铺，客服：13468723310
            "13468723310": {
                # "cn_name": "",
                # "companyId": 1,
                "username": "13468723310",
                "password": "123456",
                "companyCode": "9001",
                "loginStatus": "1",
                "shopType": "2",
            },
        },
        "customer_info": {
            # 招商顾客与客服13468723310的会话房间
            "cust_zs": {
                "tenantId": 1,
                "roomId": 5462,
                "roomType": 1,
                # 顾客userId
                "userId": 50257897,
                "userType": 1,
            },
            # 自营顾客与客服test001的会话房间
            "cust_zy": {
                "tenantId": 1,
                "roomId": 1851,
                "roomType": 1,
                # 顾客userId
                "userId": 50257897,
                "userType": 1,
            },
        },
        "ENV_IM": {
            "domainname": "http://10.255.242.225:8080",
            "websocket": "ws://10.255.242.222:9600"
        },

    }
}
HEADERS = {
    "json": {"Content-Type": "application/json; charset=UTF-8"},
    "form": {"Content-Type": "application/x-www-form-urlencoded"},
    "muti-form": {"Content-Type": "mutipart/form-data"},
}
# 常见的 user-agent 列表
headers_list = [
    {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0.0; SM-G955U Build/R16NW) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.141 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 10; SM-G981B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (iPad; CPU OS 13_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/87.0.4280.77 Mobile/15E148 Safari/604.1'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0; Pixel 2 Build/OPD3.170816.012) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.109 Safari/537.36 CrKey/1.54.248666'
    }, {
        'user-agent': 'Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.188 Safari/537.36 CrKey/1.54.250320'
    }, {
        'user-agent': 'Mozilla/5.0 (BB10; Touch) AppleWebKit/537.10+ (KHTML, like Gecko) Version/10.0.9.2372 Mobile Safari/537.10+'
    }, {
        'user-agent': 'Mozilla/5.0 (PlayBook; U; RIM Tablet OS 2.1.0; en-US) AppleWebKit/536.2+ (KHTML like Gecko) Version/7.2.1.0 Safari/536.2+'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; U; Android 4.3; en-us; SM-N900T Build/JSS15J) AppleWebKit/534.30 (KHTML, like Gecko) Version/4.0 Mobile Safari/534.30'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; U; Android 4.1; en-us; GT-N7100 Build/JRO03C) AppleWebKit/534.30 (KHTML, like Gecko) Version/4.0 Mobile Safari/534.30'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; U; Android 4.0; en-us; GT-I9300 Build/IMM76D) AppleWebKit/534.30 (KHTML, like Gecko) Version/4.0 Mobile Safari/534.30'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 7.0; SM-G950U Build/NRD90M) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/62.0.3202.84 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0.0; SM-G965U Build/R16NW) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/63.0.3239.111 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.1.0; SM-T837A) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/70.0.3538.80 Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; U; en-us; KFAPWI Build/JDQ39) AppleWebKit/535.19 (KHTML, like Gecko) Silk/3.13 Safari/535.19 Silk-Accelerated=true'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; U; Android 4.4.2; en-us; LGMS323 Build/KOT49I.MS32310c) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Windows Phone 10.0; Android 4.2.1; Microsoft; Lumia 550) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/46.0.2486.0 Mobile Safari/537.36 Edge/14.14263'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 6.0.1; Moto G (4)) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 6.0.1; Nexus 10 Build/MOB31T) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 4.4.2; Nexus 4 Build/KOT49H) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0.0; Nexus 5X Build/OPR4.170623.006) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 7.1.1; Nexus 6 Build/N6F26U) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0.0; Nexus 6P Build/OPP3.170518.006) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 6.0.1; Nexus 7 Build/MOB30X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (compatible; MSIE 10.0; Windows Phone 8.0; Trident/6.0; IEMobile/10.0; ARM; Touch; NOKIA; Lumia 520)'
    }, {
        'user-agent': 'Mozilla/5.0 (MeeGo; NokiaN9) AppleWebKit/534.13 (KHTML, like Gecko) NokiaBrowser/8.5.0 Mobile Safari/534.13'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 9; Pixel 3 Build/PQ1A.181105.017.A1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/66.0.3359.158 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 10; Pixel 4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/81.0.4044.138 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 11; Pixel 3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.181 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 5.0; SM-G900P Build/LRX21T) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0; Pixel 2 Build/OPD3.170816.012) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (Linux; Android 8.0.0; Pixel 2 XL Build/OPD1.170816.004) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/102.0.0.0 Mobile Safari/537.36'
    }, {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 10_3_1 like Mac OS X) AppleWebKit/603.1.30 (KHTML, like Gecko) Version/10.0 Mobile/14E304 Safari/602.1'
    }, {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1'
    }, {
        'user-agent': 'Mozilla/5.0 (iPad; CPU OS 11_0 like Mac OS X) AppleWebKit/604.1.34 (KHTML, like Gecko) Version/11.0 Mobile/15A5341f Safari/604.1'
    }
]

headers = random.choice(headers_list)

SZ_INFO = {
    "url": "http://www.szse.cn",
}

SH_INFO = {

}

# headers1 = {
#         "Content-Type": "application/json",
#         "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36",
#         "Accept": "application/json, text/javascript, */*; q=0.01"
#     }

eastmoney_info = {
    "yangkang":{
        "cookie":"qgqp_b_id=7c749360c7e1231e6032768bb1eb444a; websitepoptg_api_time=1698741537603; st_si=59436435978197; websitepoptg_show_time=1698741537793; p_origin=https%3A%2F%2Fpassport2.eastmoney.com; mtp=1; ct=mt_eQuBYuMNX8PqqQz2j6af0t_cX0pPa9T3FrlsP-OV30NHZ3RydkGOVd22xuIeKvbXhwkJOOXD1dWR2N11NHu3uGM2hO-8g1q5Q2X1d7t00ZXO8SNcS1hxsuqKxJ_jNpI_WnJF54H_dbtqm2UiYvSySARNyLMRM4O6RUof3YlM; ut=FobyicMgeV511IIBueXoueGEdJp-qYkQ2Erhw-Swm_HYQ-nubH0EA2ZDlmkPnXIxDNyeANyHihM5Q9K7qTn_h2FPsYI8FYmKH2QLmnev_qwkt4_1He0f63VzefeTr3zqX_2-mPEvgYtDDbY5Aa46MScydaVDNYVGN6hcaOhES534REap4TVHbz9DnrUlqpPL7LkYnJjsWkkZ84VGMLekODKCL8QYVtrxV2j6gZ-dKJ_MH3ohD7Phv2K5FSFF0dy8fuzsiYhi3M_isRU3X1SneSyIlP26PnR-93hfd2qo_fo4jIjzAe6cGJ_ol76rLgpMenkA43zdOmEC99PZsOS_cEkleZpuQbZV2W4nISTESsGNii9F08bpD7xUABmyElJX5-yquMuoWnZf5g1FW1GYlmrzuLZM6O4ivcMPbo-_RT_FQrzhXoTEMsDtMhVRqbXME4Y0gPbdzPgJaorkkS3ofAW2gT5q8ru6ODQXy37DhHuJR4Qm9YX3AnSq4U1yBzaC; pi=8478385681697158%3Bi8478385681697158%3B%E8%B5%B7%E9%A3%8E%E4%BA%86%E9%9D%A0%3BO%2FqDsVx9bwZWp9VjPeyc9qBQfqV9zKcf0HMvtdywhVWXsifF8WIkd3f2HTDTF69iGrrFoV2qU3tnXqGjgqk9WK6ipkpXrzWbOtJVhwJJ51ZWySM8xYb8svnCFz0%2BjDfQJbBx%2FozdRSlbaI2FyWbbxSVgojb6YQfHbVEoyWGrX%2BMsqQMXGlNCwoB469QjysFFAvPjAYC%2B%3BhVDYdzQ3MhuRF491kX6R1YoJT6CkBn2Z0EEadLG1VJxL%2B5DIZDwJOJmvla5ypC0OcSk0KMuGs1MvTPWM2LaCWubUb8ZIrp5Ws9qZ1IYuChYwwGtwAyWapiL%2BObYIjqya4vwG8ZfvHlvLVpgFrjsWWH6TgOvpTg%3D%3D; uidal=8478385681697158%e8%b5%b7%e9%a3%8e%e4%ba%86%e9%9d%a0; sid=139520979; vtpst=|; st_pvi=28786899498078; st_sp=2023-10-31%2016%3A38%3A57; st_inirUrl=https%3A%2F%2Fwww.baidu.com%2Flink; st_sn=4; st_psi=202310311639371-113200301712-6533263065; st_asi=202310311639371-113200301712-6533263065-Web_so_ss-6",
        "groupCodes":{
            "ten_star": [21,"",[]],
            "regular": [22,"",[]],
            "codes": [15,"",[]],
        }
    },
    "zhulin":{
        "cookie":"qgqp_b_id=ec1f1be2217b397462a1c9117814d882; websitepoptg_api_time=1704676895494; st_si=47991067115273; websitepoptg_show_time=1704676895668; p_origin=https%3A%2F%2Fpassport2.eastmoney.com; st_asi=delete; mtp=1; ct=Eus27ONH70tEIEHvxkyXinND040xI3fDMxQEeichqMWp_NTsXPAnQ43BkGX3PmLudrl49QQ45VelAefM7x1Tn-nBvuI9nzjQK9p0UN9tnDd1t64WmrcpHy3BylJd4xpEJmt6lw67WKfVJ2_G9UKmst3JeS0iskcoSoPIxYND38k; ut=FobyicMgeV7tSceLdP77A6bXB44AMEIO70PmSJv03bdyUEnFSzy1wGb9TwP4NK54kd3P1_nrquY297PS9NF4oJAWcwDjxkHxY6PwWcyQG5RcO183Ta0TeG85spNYjZdl41VggEUltaQFy5bKpdONMuhbDB4wyaiIsmnTkc2cEjNu7L6botk4nahkOzlnPwWuKhBT8qOzhgMcF_it7aKQuJE90caHKYjVgJwp2nmQP24mr4IIcFgBxNCK3pMdvgxYhLrWHeTteggh0AuNa90-nVVVY5kL3i4OGLjvCB_TwRnIHsUyrq_iPozbjQ-DXpvn5dPE-iVhpWU9w5fXrEiBwkQqAuZUyohJ8zYtOPuEXJOAo3ENMOqT6dcoWPUa3gV5k7O-qX3Zvnl8uS6K40EjPH-uq54Avu82SFWWrRvv4KNEuFnmQpH2aeUouAQCt8V323iaY4hkFkV13bQoTYnPKNUq2LeJy9yJqKA-wMjokVySuqAbK7H7IkkDnGtZqCmi; pi=2160246171097958%3Br2160246171097958%3B%E8%82%A1%E5%8F%8Bh9295719u7%3BgMFcfHb5lRJCjpu03sG%2FKY%2FZcQmrPo3EqnhyhHBlh5A6AlEp6oTWpcRT8QjbbYP064e%2FeajrrF%2B2plhvuaIZfllP89SVAeie%2FXiEFKyRzPoKnrIooxqrJqMAiiV6xJ31Y21uRHOR9oxY9qpGL%2FcB7xF7a%2Fw5jU1wb0e664wV4oOO39O1%2F6aUCZh%2FGD0xSAPNLc%2Fub%2Blc%3BdgjoFknwGVTUv79zHM2ffV3Rliuhi7xPlvK6IH4DgHoNWIPcf%2FZKopcWO55UPZvKgt3jAivkbzPPR%2B5GA0C3XEZIZRNhO%2FOnuLe%2B5v24Cqpaa9sNl9Z3%2B2x8geedWDpGFmb%2BZ8JbXNdDqYYINRCtjCSNlwV1zA%3D%3D; uidal=2160246171097958%e8%82%a1%e5%8f%8bh9295719u7; sid=136692056; vtpst=|; st_pvi=55294424073930; st_sp=2024-01-08%2009%3A21%3A35; st_inirUrl=https%3A%2F%2Fwww.baidu.com%2Flink; st_sn=4; st_psi=20240108092508975-113200301712-5611746589",
        "groupCodes":{
            "ten_star": [2,"",[]],
            "regular": [3,"",[]],
            "codes": [12,"",[]],
        }
    }
}
