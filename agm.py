#!/usr/bin/env python3

# Agouti AppImage Manager (agm.py)
# Copyright (C) 2026 Adrian Dukhie / PrimeNetwerx (https://primenetwerx.com)
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import base64
import html
import io
import json
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

GLib.set_prgname("agouti-manager")
GLib.set_application_name("Agouti Manager")

APP_SHORT_NAME = "Agouti AppImage Manager"
APP_FULL_NAME = "Agouti AppImage Manager"
APP_AUTHOR = "Adrian Dukhie"
APP_VERSION = "0.7.3"
APP_WEBSITE = "https://github.com/PrimeNetwerx/Agouti-AppImage-Manager"
PRIMENETWERX_URL = "https://primenetwerx.com"
ADRIAN_BIO_URL = "https://primenetwerx.com/adrian"

GITHUB_SCRIPT_BLOB_URL = "https://github.com/PrimeNetwerx/Agouti-AppImage-Manager/blob/main/agm.py"
GITHUB_SCRIPT_RAW_URL = "https://raw.githubusercontent.com/PrimeNetwerx/Agouti-AppImage-Manager/main/agm.py"

CONFIG_DIR = os.path.expanduser("~/.config/agouti")
ICONS_CACHE_DIR = os.path.join(CONFIG_DIR, "icons")
SHOTS_CACHE_DIR = os.path.join(CONFIG_DIR, "screenshots")
DATA_FILE = os.path.join(CONFIG_DIR, "agouti_data.json")
APPMAN_CONFIG_FILE = os.path.expanduser("~/.config/appman/appman-config")
AM_CONFIG_FILE = os.path.expanduser("~/.config/am/config")

BASE_WEB_URL = "https://portable-linux-apps.github.io"
APPS_INDEX_URL = f"{BASE_WEB_URL}/en/apps.html"
APP_PAGE_TEMPLATE = f"{BASE_WEB_URL}/en/app/{{name}}.html"
AM_INSTALLER_URL = "https://raw.githubusercontent.com/ivan-hc/AM/main/AM-INSTALLER"

# Embedded Agouti AppImage Manager icon (128x128 PNG, base64-encoded)
ICON_B64 = (
    b"iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAAAIGNIUk0AAHomAACAhAAA+gAAAIDo"
    b"AAB1MAAA6mAAADqYAAAXcJy6UTwAAAEeZVhJZklJKgAIAAAACwAAAQQAAQAAAIAAAAABAQQAAQAA"
    b"AIAAAAACAQMAAwAAAJIAAAAOAQIADgAAAJgAAAASAQMAAQAAAAEAAAAaAQUAAQAAAKYAAAAbAQUA"
    b"AQAAAK4AAAAoAQMAAQAAAAIAAAAxAQIACwAAALYAAAAyAQIAFAAAAMIAAABphwQAAQAAANYAAAAA"
    b"AAAACAAIAAgAQWRyaWFuIER1a2hpZQBIAAAAAQAAAEgAAAABAAAAR0lNUCAzLjIuOAAAMjAyNjox"
    b"MjoxNCAxNDowMzozNgADABCQAgAHAAAAAAEAAIaSBwAVAAAACAEAAAGgAwABAAAAAQAAAAAAAAAt"
    b"MDQ6MDAAAAAAAAAAAAAAQWRyaWFuIER1a2hpZQBTUhCHAAAABmJLR0QA/wD/AP+gvaeTAAAACXBI"
    b"WXMAAAsSAAALEgHS3X78AAAAB3RJTUUH6gwUEhUASZcuhwAAABV0RVh0Q29tbWVudABBZHJpYW4g"
    b"RHVraGllvdxzXwAAACV0RVh0ZGF0ZTpjcmVhdGUAMjAyNi0xMi0xNFQxODowNTozNCswMDowMGfM"
    b"XK4AAAAldEVYdGRhdGU6bW9kaWZ5ADIwMjYtMTItMTRUMTg6MDM6NDQrMDA6MDARSp1MAAAAKHRF"
    b"WHRkYXRlOnRpbWVzdGFtcAAyMDI2LTEyLTIwVDE4OjIxOjAwKzAwOjAw7WjohQAAABp0RVh0ZXhp"
    b"ZjpCaXRzUGVyU2FtcGxlADgsIDgsIDgS7T4nAAAAEXRFWHRleGlmOkNvbG9yU3BhY2UAMQ+bAkkA"
    b"AAAhdEVYdGV4aWY6RGF0ZVRpbWUAMjAyNjoxMjoxNCAxNDowMzozNhOyne4AAAATdEVYdGV4aWY6"
    b"RXhpZk9mZnNldAAyMTSBfAOKAAAAI3RFWHRleGlmOkltYWdlRGVzY3JpcHRpb24AQWRyaWFuIER1"
    b"a2hpZTRB9LkAAAAUdEVYdGV4aWY6SW1hZ2VMZW5ndGgAMjU268vGLAAAABN0RVh0ZXhpZjpJbWFn"
    b"ZVdpZHRoADI1Nji31qEAAAAWdEVYdGV4aWY6T2Zmc2V0VGltZQAtMDQ6MDAer37nAAAAGHRFWHRl"
    b"eGlmOlNvZnR3YXJlAEdJTVAgMy4yLjj12m2fAAAAEXRFWHRleGlmOlVzZXJDb21tZW50AIZn/sEA"
    b"AAABb3JOVAHPoneaAABd9UlEQVR42t39d7RkyXXeif4i4vg015fvqvYG3UAD3SC8IwwheiPQgBJJ"
    b"UYYEBcqMZs3S03qjNxqNZo301tN7a0aEgBFF0Q1FUSIJScMlcUg4wpAA2hu0t9Xd5a9Je1yY90ec"
    b"zDx5q6qJIgE0MKfX7Wvq3sxzYu/Y5tvf3iH4Olyf+J2PLn3/3r/4c/z2v/qf5987BICQwjmwWKMB"
    b"+OEP/Y9f0/uof/dOVD/GVQanLUKyamv9PU7bH3PGvcZpt+EsTkhxFiHvEch/i1GfFIEZYQQicJQD"
    b"6H7o3q/HMn1Nr//827++9P33feAnvqq/C77hdyoEUggQOIwBByBovviaXPXH34iM/deuNMg0iGyu"
    b"327y+uf0uHivmZQrrtJgAStwiGtFFFyr0uhdKon+sxDqfw/S5B5dFDbOJPWvv57wJ+7+hi/VN+IS"
    b"X48XvZQFmF2/86//F9zsja2e//wv/sw//Jq8t/2/3g4CnHXIN46xX0xvs5X+WTMuf7QeTLZMUSGV"
    b"QiQRyADhHJQaPamw2qLSiLCXnFRJ9GsiCH65LqbPRGGKsxFCaMKf/PLXTRivxPV1UYBX4rJ/+HaE"
    b"Ejjt0IUmSKOjtqr+kp0Wf63eG9+oxyVCSeh1eKnM+MppyfYIrNYc7sOrD1o23RQ7zHHOEXRjF/bS"
    b"+4M4/phQ6ndsVW0LGROEz1OV1xH/lc+/0o/8Nbm+5RVA//7bkbHCWQfaIkPVt5X+XpNXf1MPxm80"
    b"o6nCOWSvwznX5QvPSO56ynF+CEVlmRYVSQDH1iXvvFHxpqOalWqMnpQgJWE3LaNu8hkZh78gw/QT"
    b"Js8LRIQQhrpQZD/7hVd6Cf5c17e0AthPvRshBM4YRCcK3aR4my3qn9fD6fvrvVHHVRrVS5kkK9z7"
    b"UsRnHtY8d95RW4F1gkpb8qJCCocSkASOVx1WvP8WyW1rFcF4jJnWyDgg7KW7YSf5uAyjj8qVI/fa"
    b"7ZcsTgGW8K9/8ZVeij/z9S2pAPaz7wEpwFjEOz4Jn3n3raas/4YZ5z+m90YHTV4go4i6u8Kjuymf"
    b"+YrliZcskwpqA7UVGAfaOvKiRDivAIGESMJqInjdccX7bhBcHU9xwzGmtoRZRNjPng/S+FeVCn+l"
    b"2jnzbNA7gDMRQmqin/2TV3pprvj6llIA87n3o7sdwtEIO9HIfnCEov5xM87/ej0Y3WTGU4RSuH6P"
    b"k0WPTz/iuO+pmkEOxgpqK9BWoC0YJzDWUpQFOK9PgYBAOkIBoXAc6Arefn3AO044ttwYPcrBOcJO"
    b"4sJeel8QRx+TQfw7dpLvCJUQiJOU5nqSn//MK71UX/X1LaEA9jPvR0QhOIerNSJRXVfU32Om+Yf1"
    b"YPQmPRwH4FDdLtuizxeeEnz+kZpze24u9LoleIfAOTDWkhcFOIcUIATeEghHICCUjlA4Tqwr3neT"
    b"4o0HDVkxRo8LEJKolxRhN/1UEMa/EMTZp+vJtHAuQgrLaKpY/3989pVeuj/1+qZWAPOpv4BIlJeM"
    b"sYheN2A0fouZTj+sh+Pv0nvDrq1rVLfDNFnl3hcUn32o4vlzlryGarbjncQ4MNa/rgeiGguQ+6hf"
    b"eIgCIdzcGii8awgldCPBqw4q3ned4tZ+iRyN0HmFikKiXroTZenvyDj9WLB1+P7q5CnrXIJAE/93f"
    b"/RKL+PLXt+0CuC+/L0+nzdw5j9+lsPf//ZbbFn9DTMcf7De2T1kiwKZpJjeGo/tRHzqgZpHT9ZM"
    b"S+/jKwvIiMo4tHE4B64BnVzz1NZY8mKmAGKhGgKkcARBgBIOaTWhhFAIVmK482jAe6+WnAin2OEY"
    b"WxuCNCbqdZ4NkvRXlIp+tdzZeT7obmHJkFQkf/8PX+klveT1TacA7svfA32BGzhMqQmy5JAtqg+a"
    b"8eRvmN29W8xoiFAKVjd5qerxmYcq7nqsYG/i0FZQGbAiJM66WCcYjScYs0AZ23ijtZaiKLDOghMI"
    b"sfhXAQSBYmWlh6k1VTFBOUMoBIFwbGWSd5wIeedR2DRj6tEE6wRRJ7VRp3NvECUfk2H6cT2td4SK"
    b"SMSUie3S/X/+/iu9xEvXN40CmC9+PyIMwIHVNSpSXVfV32Xy4sNmb/BmMxyEOIfqrbAr1/mTJy2f"
    b"f3DCqQuawghqIzAooiQj66ygrWVnZxetzVzoAtfscY9FegXIPYZwidVwDpIkZmNjHWcN09EQXeZI"
    b"52OEWMHVK4r3XB3xxi1Lmo+pJjlIRdzpFHGn+ykVpR+RUfwpM7WFFTEKy1gHbP6j332ll/xSj/zK"
    b"XPbeH4JmwWVnJXDjvTeZ6fTDdjT6bjMY9JyuUb0eRbLBQy8q/ui+CU+/WDKpoNBQGYGKUrLeCnGc"
    b"orXhwvY2ZVnNhU1LDebv24oB2v/k3OzXHQjodDpsbKwjgWI6YTIeYeuqCRShEwhu2Qx534mIWzs1"
    b"YjymzGtUGJP0ujtx1vldFaUfizeP3jc9fc5qEqQz9P7Rv3+ll/6VVQBz7we8w3WW3YceYf01t91k"
    b"y/Kvm9HgL5nB3mFX1aisg+1v8PROyGfvnvCVp3P2JpbCQKkFTkak3T5p1kFIhTGWne1dJtPpJYTu"
    b"Lq8AS8J3S65CCMHKSp/VlRWkEBijmU7GFJMJ2JpI+qBxJZTceTDmPVfFHFcV9XCCrg1BmpL2es9F"
    b"SfdXZZj8SnH63HNq7RBluEpgpqz/41//6hfta3y9Igpg7/tBxKFrcKefwVY1Ku0ctHX1Y2Y6/Rk7"
    b"2H2VzafItAMbRzg3zfiT+wbc/eCAc3uaae0oNBgREKc9sk4XFYQ4J7DOMRgMGQ6GuH3CXlwLpZgr"
    b"QPMz5xzuMkVJKSXr62t0O12E8K+j64rpeEyZT5HOEAiIBBzMAt52JOMdh2JWdc506OODpNOxaad/"
    b"fxAmHxVh+rt6Wu8QpYRaUwQBm//kV7/hsviGKoC793uxQYLA4rRBhqpjK/sXbFH9vB0P3mqn41BE"
    b"IWrjEEO1wf2P5Hzxrgu8cLpgVFomtaMygjDukHb7hGHUeHaf108mU3Z3dnxQN3+8y5eZF0GgTxHc"
    b"zOxfZmnCIGBjc4M49rVmKQBnKcuS6XhEXRYEzhFJQawEJ3oh776qz52rAcF0Qj7OETIg7fSKOOt9"
    b"MojTX1Bp59PVqCytDBDWUUaao//Tr/3fTwHsgx9ACIE1DrmSBG6Yv8HmxYfNZPw9djLuizBEbR6l"
    b"6hzgiWen/PEfn+XJZ8YMcsekcuRaIIKYtNMljBNAzdM6gKqquHDhArXWl3mo5ThA4DwQlM+ygEsJ"
    b"/uKfJUnMxvoGQRDMYwRvELw1mY7HWF0R4uODVAluXkt571Ur3JQIzGhCkWuCMCbt9rbjrPM7QRh/"
    b"LDu8cf/ghYFzKkQ4y4F/+rH/eyiAe/hHmvo8DJ86Tf/6Izeasvxrdjr+y3YyOoK1qLWDuI1reWkn"
    b"4O4vneTBh85zdlczKh25Bicj4qxLkmYgJNYCDaIHYIxhZ2ebPC9AuEbAl3rMZWtgGhzAWtv6/f1L"
    b"ss+VCOh2uqyurXpiyyx+bJBEaw35ZEI+nYCuPawsBSuh4o4DPd59eIXDwpIPJ9S1I4xT0m732Tjp"
    b"/HIQxr822Z48H630sUGGMBWH/9//67emAtiHPsBn/9m9vOPv34GpNEEn27JF9WNmOvkZOxreZusC"
    b"1V1Fbl3DhbLH/fed58H7z3DqQsne1DIqLbVTRGmXJOsiVdCAOX7RXYPmOGfZ3dtjMhkvB25flQIY"
    b"8jzHOvcyC7FIG2e/JIWgv7JCr9tbfgfhA0aBQ+uKyXhMOc1RzhJJQSQEB9KItx5a4c2bHTqVYTIq"
    b"fHyQZTbrdO8N4/SjMkw+Xk3MrggS0mKXUXqAE//8f/nWUAB33w/hwtB/rS0yDTJX6vebovh5Mxy8"
    b"3eWTUMQJausqRuoADz0y5J67TvHi6SnDAsaNuZdhQtrpocII6wTYBqdrWWXnYDwesbc3wDlLE51d"
    b"4qGWFWD2f2sseTsNvOyyuIteW0rF2toaaZou/+VcSfzfVWXJZDxCF2UTJHpFON5NeMeRDV7bz5DT"
    b"kum0RKqQNOsWSdr9ZBimvyDDzqfraV1alSKcZewEt/xv//ibVwHcwz/cmHuBWO8ruzP+NlvkH7bj"
    b"4feZ0bAvnENtHqTqH+Xx5x1f+uIZnnx2yN7EMq0cpRGIMCHp9AijGOcExjlv7t0+4QpBnufs7Oxg"
    b"GlLpxQpwMbLjlrIA01KAl8sY/GuL1o+dc4RRxMbGBlEYLtuWxlgIIfwtWUs+nfr4oMEPAiHIlOKW"
    b"tR7vPrzFtXFMNSkoSk0QxGRpbydOOr8TBNlHV4/dcP+55046SwoYrvuFf/DNpQDu0Z8EFeCqguL0"
    b"hPRodp0t679mxqOfMIPdY64qUN0+Zv0oz+2mfOnuHR59bMD2yDAuHXntQIYknR5xmiGExDbYvXNi"
    b"KTWbibiuK7Z3dqiqamnRL/t4S8L3l22CQDfPGrhEENhSqjlW4JUSAWmasr6+hpTq4ndvlGYWHxjt"
    b"8YN8MsEZQyQkoRSshiGv21zjHYcOsIVkMsypa0cUp3SylWfCqPvLQqW/VuTVyTBepVQrBHbKjf/i"
    b"b72yCuAe+UtUY0fYlbiiRHa6m66Y/LCZjD5kB7uvNtOxkHECa4c4Xa7wx/eNuf+hXbb3NLkWPp8n"
    b"IE4zkrSDVGoueJ/esRTpzxjE1hp2dnfJp1P/43kk3qz2HNhZoDuOi828V4DGAriFmb/sKrVfYo4U"
    b"Cvq9Hv2VFcTMArWUcf5ZLG6prmofH+Q5wloiIQiFZCuOefOhg7xhfZO0dozGBdYpkqRns7R/dxT1"
    b"PqrCzn+sS7NnZYe+3uN8eIDX/MJPfWMVwD384zjRLJg2iE4/dUX+Pjsd/7wd7LzTDHYihEOuHmBX"
    b"bXHXozVfvGeXl84V5LWg1KBRxEmHTrdHEIZY67DOtfzx8hJ6ZfDWYDAYMByNWoJu39ySNjSvtz88"
    b"bNUC8hxr3dLfLC1OGyG8JLIIQkhWV1fpdrsNr2BWcJ79dsvxNLR4h6AoCsbDEVVRopwjFIJYKK7q"
    b"9nj7oaO8qruOzTWTvELKiE66kmfpyifCqPsRGfY/U0x1aWWGcJoiTLnzX/zQ118B3CMfBCk9MePI"
    b"MenOnL7TlcWH7XD4A2bvworTJbK7wjQ9yIPPSz5714BnX8zJKyhMg9sHCZ1ulzhJkVLiAGsdxmjq"
    b"qqIsSwTQ6/ZQgY/+Z0Z6NJ6ys7PbEtp+ubV3PZcAgi4NBV8EF7VdiltseP9vblkJHARhwObGGmmS"
    b"IIUvL0sBuq6ZTqcIKYmiiCAIkEohpQQn0MYwmUyZjMaYuiZEEAhJIhU3rmzwtoMnOBH1KacVRWkI"
    b"g5RuZ3U7jlZ/Wwbdj/UO3vTA3umTDpWCNdz2se/7+iiAe+wvQRBAVaHPnCU4fPhaW5Y/bUejn7SD"
    b"7eMuHyOSFL1yiCe3Mz7z5SGPPDVhOLVUxjNyUBFZp0eSpAgEVa2p6wqta3RdUVcluq6xxiCEoNvJ"
    b"WFlbJ4pirBPkZcH5CztUtWmWvu0aWiE47k+N7AUsEULmP3QtI7Ik/EsgimL2yStjGsdsba4RhyHC"
    b"Ocpi6nd4VXkdlQoVBARhSBBGhGFEEIbIpoYxmUyYjie42qCEIBCCfphw+/oR3rx5NRskTMYFtREk"
    b"UY80W38milZ+JQi6v1qNByeDdAsrV5F2wm3/6r1fOwWwj3wQIQU2L5Hd7gZF8QE7Hn1ID3Zud6Oh"
    b"EIGvz79YrPK5+wvufnjIztBQaUFpwImQJOuSdroEyiN4RZ5z9uw56qpE4PPkbiLoZZJu6k39+V2L"
    b"FQGd/iphnHBhZ5e8qDEzd0ADCM0Lfl6C7pLwr2irjH8u6zwh5HLWZGnnX7pkPDP3qqGT9Topqys9"
    b"8vGYcjohCS3HthTawGDiGEwdk9KhHTgkSZaxubHp4x+gqmrGozHFNEdaSyAkoZBsxj3esHkNd6we"
    b"J9KK8bjEokiTVdvN1u9Jwv5HA9X7eJ5Xe0plWGe5/d+868+nAO6P3ok7cMxvrDQO3Dh/n8unf8cO"
    b"dt9lBrsx1iD6a+zKDb70uOUL9ww5faGi0FAagXGSMOnQ6fRRQTh/Q4Fje/sCuzs7BBhuOOi4/VrB"
    b"9VfFHDsYsN6BSQn/5xcNdz9SUxqFUyFFbbHM6F3CB4zN5pxhBDPhi31PJ/Y/tFhmBF2kMkvB6MUK"
    b"NetuW/AIPZcwVII4kAhT08/gfW8MeN/rBFjJ+QGcPGN57Pmau55ynB6Ak4rNAwdJswxjHdaBdVBV"
    b"JZPRmKooUM4HiYkIOdbZ4E0HbubG7Aim0EyKEiUTOsl63onWPxEFvX++vnrgs2d3Bk5YxRl9ju/8"
    b"je+/rIxftjfQbhz2rVNJlrjh8G+avb1/YHbObbqqRHb6TNNNHjgp+ezdQ555ofQ8PCOorECFCb1u"
    b"nyhK5z6ehm+n65oyn9CLHW87lFPVlo4LuDrNOSYtQaFZj0L+0vu32NgI+fxdBaOiRgSK2vd/eBPu"
    b"/Mdi67qlUGCWwIm5qV4ID0ACgfSKNFcd13o1QZMiikVMMcvxG7BnTiKVniCSKEeiarbW4bvfk/L2"
    b"myvUhQu4ypKKiEKFPFE6bslqTvQi7j6TUE7HpGk8z3xAEMUJYRhR5DmT0YSiqjGi5unReU5NB1zf"
    b"P8abDtzK0dUt8mnFzngvHav6e/spr6t1+I9lEP+qdbbaDA69rAVQl/uH4nPvQcUpqCCkyP+22dn+"
    b"R/r86VUhFWbtKI8N1/iPn5vyqS8OOHVeM9VQaIFTMVlvjW5vFRVE87RONOZSAZPRgCqfcNtRx0/f"
    b"uUd/OOa+JxSfeDLm5DaEWLpBRT/R3HBjj04/5MJ5gzE+ip6LuQXOzIUqZ5w+kFKgJCghvImWnvsf"
    b"iJnJdlhTo5rGECX836vZ3zf5u2zl8nP28Oy1pN/1iYJO4OhHjhuvUvzY93V54w0VcneHnfM1X35a"
    b"8VtfDvijBx0HJmO++4Ypt94Y8dDZkFFuiaPIB7wsrJoPHGOSNEUoSaU12hqMs2yXI54anGKgKza7"
    b"h+kn60yrknGR96WI3iZFfLZcNfdTGv7qa3+Kf/PAr1yZAvz9HztKfPAgLp++346G/x997vSaSDvs"
    b"do7zX+4x/J+f3uGZkw0rx4AmJOms0OuvEUXJvES7EP5iwUd723QCw/e+EV6zNaIfVmyMx9RTzR+/"
    b"EPEnz4dcGEoOrTm24gEnjgVsHUw5d96S57MdKuap+wxwmQnPN3mIhufvq3Kzz6H0uzVU/n4wemHC"
    b"Z8oh3Xx3y0YpZEspZu8RCkcoIZaQBo5uYHn1tYof/Z6Mm7Zy3GjIA08Lfu1zEb/3UEi1V/Oe3oC3"
    b"HMk5fp1iY1Nyvk559qzFIoiTZIF/MHM/AiklURwTJzFOQKVrjHNUVnN6us2zo1MEYYfD3eMUVcm0"
    b"ztNQpTcldfppZ8X5wKb84kP/6soU4H/6b24DPcmozP+gty+8QSAYdI/zm3844ov3jhhNIddQWUWY"
    b"9uiubJCkHcCjeO1qncAhpUMJwXQyRE9H3HBU8oNvMnT0CBlANTFkk5zDQcVOFfLUXkLSSbjlWkc4"
    b"GXBoHQ4djjl3wTKaLIfqUji/I2dCnAlbQdT+kM3nwBFKgcKCqQmlI1KLvwmbna0kjQVZFvxMYSIJ"
    b"sXKkytEJLXfcIPiR9wmORiPscMRYdvi3nwn5yvNwQzDhvSsDjqQVW1cFdDcUYQTZWsKDzwnGuSWM"
    b"E1RT9GorwmwdlVLEaUIYR2hjqHSNc47CVpwcnUI7wdX9a8mrHBybcZDtHuke/MykHrl//eAvXVkM"
    b"IAnAiWtNMX6ry6eIjcN84ZGaBx4dezDHSESU0Ov05zvemsXO9NvUzXn2Sgiwmmo6IQsdd94SsNnN"
    b"MVO/w9YOK3bOG465gu8It/lUcZCnXgzYNR0OiCn2/DY3pAU/8o4uH/+84pEX/CIpBAZ8RU/4Sl3b"
    b"lM9Ne3MfM9/tnMUEDmUcRlvUHKDxvt40wZi2NA0lvq/ANmijxFuAWDmy0PKmmy0/8GbDWjmlHmrC"
    b"9Q7P7yScOpdzW5rzlmRAiCbpKrrrzftYw/VHNLdeG/H5B2vqfEIYRs19zKU/TzO9xfOWIowiimlB"
    b"Pp5SVTXWwj3b93E4PcjR5DB5UVA5/d3nyr2PGilfupycL6sAvrgmX+WKfBMcA5tx/yNDKg2FEcSd"
    b"VdJOD5C+4aKltW1CJS0/WpUF0lYcWRfceatCVPnMg5P1JFtHFKeeMfRtxdVqwpPbEU89p9i6LsSZ"
    b"HL094khQ8sN3dvhPIuWhF0Mq4zDMUdl5j1/Q7N5AOKJIEMeKJJGsrsVsrMf0MkHGiHIvZ1DFjEvB"
    b"cGgZDTRF6chLS1G5eUdRZQW18UrgWg0jvdjxjps07781pzPIqa1DxYpaBjz4uEbnhpvSMbHQyAAO"
    b"HpFEkZtjFakoefNrMh56smZU5jjTQ6qQeWYq3IKkOlMC59HHTrdDkiSM9kaU44rCFTw+epLjB67C"
    b"FCWlqU4kuOst/FkUwIFwG07rUCjB3tSyO6jn7VVCBtS1QUjRxNOLvHmmsYLFB85S5WNSZbj9loQj"
    b"awbzUjXP4YWEjYOS3fOW8Y7liJzyeNnngUc1t18dkYgCZxwmr9hA84GbS7qizz0vRVSNBoSBJEsl"
    b"3SxgYyPhwFbG6lrC+mbC+npIP7OkYUlERaAnuAt76HO7yE4Xk6TUYUpuQoZTy86u4cK2ZmfXcPZ8"
    b"zfldwzB3jKaOWvsAczW2vO/GinceHxMOS4wAESmEEpwdSx54vKLvStYpsdaxtq7ory0WxgE2L7nt"
    b"ascNxyQPPF1T5VPi7so8aJ5VQWkp+WyhtbUYY5CBwgqHxXE2P0/lDA6BtiYRyC3xMsn+JRXg1C8f"
    b"myXXITiJENQaauPQ1mGtZ9PUpgI0YRChAoVoqFat+0U2ubKuKnSZs9WD192WEFUXqI2lrSZhLNk8"
    b"JBntWjJTsWILnjoZ8MK5kBtTCdbgDDht6Jkx33m4pBdsMuhssr4es7ERcWArZW09ptuNiWNFoCzC"
    b"lrh6iKsmUJZgDXa8jSuG1HlBoC1BrQnUhCwM2Mgirl0LcdcrtFGUZcBwZNne0Zw+ZzizbdnbM1yv"
    b"RrxpZUIwMb5TPJQ440AFPPS04PQFze1iijCGIBVsHVSIZq/MhOJqzWpQ8m2v7vDE8yXjIifKukih"
    b"MO7SknPOUdc1WmsPkzfFLuMsldVoHE6AdUI4JwPruOx1SQVwpmoYOFa5GQWnQd9s4wddcyPWGowp"
    b"CHRAGHqc+6K82znyyRhpa645FnL1QYPdGTN75fb9RZGPuKy2HGLKg+OMh58KufbVEZgpaHCVxdaG"
    b"VDj+whsEwVUhUQxClkDhX6gUuBIsjTOfq6TD5QNcMZxbK51PETJAhiG21DApGqvk44IUyJzj0Irj"
    b"VV3Qx6EqLOZsgRnWaCOQMQhhkYFgWId8+VELleZgWlAZ6EQCFbY3s/MQkxW48YTXXN/hD9cFe6dL"
    b"qrIgSDpNDrAohgForakbuJymEAUO6ywWO2dDzwpnzknh3OU1QF7yh+EKYnUFZ03ELAoVC5DVNYSI"
    b"duFF65qiLKmqyoM+LeTUU6+mhMpx6w0hmd7Dzur4s0tArWF3xyGVv/mDIic1NQ8/bdiehAjrcNri"
    b"aoN1guDQCslqSCgrMCWurrB1jdX+wxmNM4Z5PioFzpS4YuCfSsgZkQ89Hc8X1RmHq8FWDlcaXKEx"
    b"RY0pNbbWSGOIpSHpSYJOgNHO/672AnvyTMBTpxwHZEVP1H43IhjszQzrDLb2kjWTkgPRlJtOKFzT"
    b"rTRDGWdrY62lLCvKosQ097lcvm5B4FJhhcQisb7F9coUADzS4RxiHtW7Nne+BZfNojwhcM5S1zVF"
    b"UVDrGtfU8MQ8FRSkocNOcmxp5ovhLYFguOcYjxxKgQwEMZoDTHnpguWxFyQCidM+Z46OrBFtdHy0"
    b"6uzFpkS0EymLCARIhyv3wJo5miOk9L+ia2yVQyARsnFl1uGaD6yY3WiryuiI+qFXghpsDVUluPcp"
    b"KAvH8bBACUcY+fXZHTimE+abCQfOWMzEwMTQjZv+xFaZ2zpLVVWURYHR9UX1jEtIDp+jNIGV+DMo"
    b"gBP4RZrRpWdRvVv278sY+aIFy9rmpkuvrVIp4jih1nDqnMG4ADPVmFGNLQxOQ5nD3gWLNf5losgr"
    b"3RExRdeG+54VjAuJc4Lo8DrRVt9vgDmbZ5ExizZCCBAoCAOoh1BNFwoSSIRqhO0ctsyxtkYkgU8h"
    b"Wks6e4s2P2W2guFqjMpCbA0vDQIePgVrSnNYVQgBUegVp64dO9sOU4OrHWZi0EOLzR15rTh5Tvs0"
    b"L44RQlBrTVkUPs3bR4tySw+4EI1fBYlFYJE4IZ0Tl9nnl1MAbRvkY5Z3ONdU31owrGv7VVog+WJ1"
    b"jDGUVYXWmiAI0BaeP63JSfxurh0uN5ipYbxryKcNgGSbPF45VinZoOKJs/DcTkB8eI3oYN8HU4Kl"
    b"be9meO38fnxOKOIIR4md7oJtCgnSB20ikPOIHGNx0zEuBJEohJL7dtu+HsIZXqcg2owRWch9LynO"
    b"j+GoKkhETRg05STncBYmI0exa3Eji8kdtvauaScXPH9GYxoIuCxLyrLC2MWOdy1dXI4MFrfnFcDv"
    b"eicWinBlCtBMUvDWfpaHNrtq3kGzTwX3BX7zoopzlFXFeOqDoRfPWbanoTdPpmF6aIfVDmucjx+a"
    b"7CEOZ6NcHHnlGKiM+EAfKQUX2fyLch2/sCKJIFa4yQVoTOi8oSNQzU53cyvgygo3HSN6ISKWi43Q"
    b"rizOYor22wcCtRYz1JJaO3LjHy1u+kec9bpnDbjazz0QDh+gSsXz5yw7I0dtLKPJlKrWF3NZWm85"
    b"E0Gbe9RGDm3zYfwszCtTAGt8YOTdp2joOPud7OUjy4UsvBceT6ZM85Lawu7IcvKU9gGYBacdToN0"
    b"vipnrN8tQkCoBC/KLmddzG2HDa/aHGPKapnm5dw8AFraFVIg4hCRZbjpBSgmrWygucfGBSxdxmGH"
    b"E1xdIFZjRCTnqdsirlhejnl1sK558+GCE6uWZ+qYbRIC4RDOxxHGeHxFOB9oop0PbIXkqVOOceFR"
    b"x+m0oCyrZRqCaHMNZ5tRXCR6ZiITAicETgrhrlQBhBUL3HPm+q1dRNPzRonWztjvEZqrLCtGowna"
    b"eRLEqIRnXrRoLef1XKcd0ie087eRwB4pT7kuRzYE3/Pamr7MqYejhXLuU8r2g4pAeeFXY9xwG1eb"
    b"fe1fi+rPHIlodqSrDObCAAKL6Mf+98Qi2J37jNazutqihxXH0oLvuaUmSyWP1F1yG3iB20boDi90"
    b"478X1jGtJE+fhrqBnGtjGI2nGGPmb7fQwP1008XtLDZdkwEIgROSK44B5otrm9Eqdt/D7r8FsRQq"
    b"zfXDGsN4NEYbH/EbJ6mt4ImXYDRWoH26hXZI1wroHZQEPFT1CbOA732T4prVwoMekyl21vff4gLM"
    b"Aj9HQ89JY5zQuN2XoKwQbpkr4Gk80k8Pba2gcw4M2GmFOb8LXYHoBA3iyYJfMLfB/m/NtMaUNRLN"
    b"nYemfMerBXsi5uGy54Oxhedpon/nA14Np7clJy8IjPPzC62FsqqZTPKWuxULJb0UEXZJEF74FoEV"
    b"uCt2ASBmoHcL9bnI7bXWsqWZwuOBwsFkmlNWdeOTvG+qreDkBbj3WYmuvE/EgGp2vXMO4wSPVT0u"
    b"EPPW1ya84Xrn/XdTvtWj8cKcXxQKCEQYIgKJ23kRN53QKla0hC0QQjZASjs0aMgftcXsTrHbgyYe"
    b"UI2SLULwmUCctuhx1RS/ILIF732V5rarJY/XHZ6t0vlGUqKxMsa7v0kp+dyTivMTgW4wK9vgLNO8"
    b"oCzLS7jf5fVv7zuHwEofADopvRt4GSz40kAQBtxsYdycDeMu+fZtGrWY063KqmI6mS48Q4NMGSfY"
    b"K+A/PJZx1+kOzoi5AgTSV/POmpTHq4yrj4e8+w0hYTEAZ5n1YtrJtAGSmkd2rfwsUBAF2OFZGO+B"
    b"tq2ewratFCw5WRZGxdEIqTSY8yPceIrIgiZeaGMgDQg21ZhSL3J3Y+kz4rveKOj2JPfmXfZMiBR+"
    b"7NzMJRS15Pee6fJfnk3ItbeQdrbnnAd/xpNJA/yIeRYgWrGH/2KRqrsmG7KNFTACzJUqgGv5uHln"
    b"jmsW+jIqMOfgCT9+bTQezU3/zJD4oN9bgdPTgN98coUHL6QI54PxOBRUIuCRukfaC3jv2yLW1QCT"
    b"F8tNPnWNHs2Uq4VPCIEIAly+hxtuYyvTzP9x+z3GbIUXlq4l0PmHcdhCo8/t4XQNUcBcC+epnUNP"
    b"qhbzxb9WPc65enXCu+8UTIOIr5Q9rFC+SgkYI/nDF7v87nNdBrVEuyZqd2K+kwVQ1zWTybRR9MWi"
    b"X9QF2dJtK8FIgZE+CLTyChXAWjF3xj42E/uRhqXdPl/85uknk4lv2ZrpkV2YNuvEHKg4lQf81rNr"
    b"PDHqoKRAKslztsc0THj76yNuPpRTn9/1QmwRPp0AM5niynrepwcOoSROT3DD87iqoukj3xcwtrKH"
    b"usbVumXh9gU6zpMB7LTCXNjFOeN7IuYWwE8ys5UB2TCEm0Vx2qG3B7zphoJXXwMnbcYLOkMpj6V8"
    b"7lyXj7/YZ2SUT0KFnHMQ7MynN4Iuitz3SohFDjDvO9y3G50A0yiAlWCUcFZdoQLMoFVnW45/H/ly"
    b"/xvPTX9ZMp1OWr/u5rWDhRXw/C0rFCfzkN98fpUnRilnXIenTZebrwt5x+0Otndw9SLiF+33qjVm"
    b"NG1lJg3OPzyHK8uGLeoukvts9zvncFr717/YBLZ2QxMPTErMYDivyc6AHT1t4NlLwBA216TjId95"
    b"h2VjTfJA3mPXxPzJhS6//WKfUS1xHq3zgt+Prc6CaesYjydoo+f11rYnY9/3Vi2sgJUCc3kk+DJp"
    b"IO20bxEItrlqy71P/nttDKPxCDMbuNDeeTO/5pF5b+Kk91VPTyJ+7Zk1PrWzQtQNedcd0C32sLle"
    b"0j+3MD++/DmZ4Kq6eS+Dm1zAlfli5/8pl9MGp02LZXFpRfCBHthJgZlM5qtkC+/7Z6ikaKVBrsFQ"
    b"zKTiqnTMt98uGKuA3z2zyr97oc9O5X20EKKxsn7n21Z9ZOZtBAJd14zHk6WGl/1KQBNsWymwylsA"
    b"K92VZwGSRS+Wc8vWc7lzbvHUDsdkMqaq6hYrwC1lDu3PtlEcKb0ynCpDztYhb7zFcHU2wIyL1jAI"
    b"x6Ig5eZ1Dqdr9HiCcxZX7OHKiccVlopVLMLTpZ1Nw/Wyl4oFL7nFrHGYPMeVBVhHPanbxKcFItde"
    b"MyOwwwl3Hhxx0zF4ehqyU8t5mcw2t3JxbaV9C/5fiqLws43hklZ49vdWOe8GFBjlMOoKy8FOqgaz"
    b"bAFBs2rgvjedwf9FUTKZTpsmi4XFEPvathcVwEZJhEApvxOu2dS84egAN5n69HAe23l/J5RABiBD"
    b"EKFn39i6wk4HuHLIjEe16BATS+iQ2Je1OOPLy/vDBNFenjYA7xzOGMx0jJ6W3nD4ocKIoPmQLJDD"
    b"Jto3NYSTMe88MWG9Yxte4r4S+7yYxiWtl2h6GcfjMdroxcK2XMDsdXRLAXSAMC/T/XFpQojz1UDn"
    b"bLP7xELTZ5/lYqW10YxGI6xpm41WSLyvbj3/JLy1UVIQS8HNnRy7XVKtCF9BE86HzAKEUogwhChC"
    b"JKkv2Tava0Y5QmhkG7C5SPD7ltVTZnDGo0/CtVfy8m3iTkM51KhOROe61aZNzccT1JWPK7TPPuZR"
    b"uRHkE0u8N+L6VHJukvn4wSxmFC8ZHLdYtv3Yi9aa8XjMylI7ekupJdjAzXe+DRdDsr9qBUA3Urau"
    b"bZ+WAZdmq1nntXI+qKFVKFr8/2L4alaQkw2//mDHcjypePFxTZwKVg5IVrckyXpGsNJF9lcQnS5I"
    b"A1WOKwp/+oMB4xT6wgRVWmQ3QDb4/ctUK2bRlRdUuzt8HwdvvsMMmBL0xFGPHZ01hUwkKhS4SCKy"
    b"LoQxrnbY0RQzzCn3pox3a/Z2HLvbFuUst/YrvjJM2av8bGOfOYh2Kr+8EffbBeFdQRzFZJ3sonFY"
    b"rgkCjfSWQAe+vnJlFsCH6QjLIkK56DVck6IUPk+duQnR2kn7W7abaFnMuPzCH84QSbhpU3Ogqxnm"
    b"MNwxjHYNO2cCDrwqZPPQKmk/BTPBTka4WuO0AN3QHzox+jyYQYmrNC5WyM4CvdtPFJnn8Xbfs7Wt"
    b"QGstTOHQucOWjnrqkKEkyBTOei6DEAI30Yi4IsgyzFqPSRFy+qzjwrOGMvdmf3MNVlY0xwaW8U7T"
    b"teTm9I2L1nfJXbUsqbOO8XhMGIVEYbzYnE2aZJVsPgRauZetBl7GBTRIoBNuefe3a74CXWuGw5np"
    b"3xdFi/1BipiTRqV3mw212tGNHDdu1igMQQRSOayGfK/m3D3nefzJGnfjVdz52i5rnRDcHk7PwBeF"
    b"zBJEpGBc4Rp+nKs1MgmRaej52xe516biuU+5503GFkzlBW8qHy/UE0/9itYiZBrg6tIXzhDIJMPE"
    b"KS9eENx1X8nayQuEk4JKeyWKIodSgkxpbl43PLOnqKyb9zEYQUP6WDABl/WyTUrxpNDxaMzqaji/"
    b"cW/AnI/+A4EJfApoxJVaAEeDkHkXMItql6d3OEbjEVVZte9ySUEuVuhZrX+Zv7/ZsRxbKdF7Dqk8"
    b"MbQ0FtE0mzx60nHvowPufqjiXe88wGtuXicTL2HN2OtAqBBphBtPcYXxQZmQ2GmFK2pEGiIyXx9Y"
    b"esjGxbWLWA5P7dJThykXo2N1Abr0tDa1EiNCAbVASIXob3AhOsif3L3HH31xwJkLlr/QlVwTOoTz"
    b"AWzSsCutttywpulGIaWR1I0hk23j1NrQS/ALC0xFAHmeE0cxcZy07YR3AUpglEMHvsJ6RQogZgxN"
    b"Y+cVOmZ17EaQeZ4znUyXd81lrladaNFfJxetWtdsaTpBzdj4B4sSga4EzjoKIziVh5ydwOjRKc+8"
    b"cJLX3Nrn3W9Z54b1gKAa44RDdiLMjo9f3FTjCBCR9D5+UiFKjUgbi6Ba5dxWlGW1w+SgS9ucKOqv"
    b"OnfUuffVMpKoXuSPmQkC8nSd+57v8Ok/Oc3jz+TsFoLCCk4pxXHlhR8H0Jx4Q60dW/2KI92IQSkI"
    b"Z91Hwk8UaccBbeG7GWGlZcFckxVIKee/74TDKLDSYQIwYVNwuyIFsE0WYC3OWm8FZpi68FSv4XC0"
    b"NGFTcOmgS+wzDLPjWMJG+N3IccMhHznbBpINAohizxMsjOBcrhjWktI68oFj90sDHntqwhtvS3j3"
    b"bYrDhx2y28EGnjSKcbhc+5NBm13vtIVx5YGbNETEi0e3GkzpPEXLLBsvUzrqqcVZn4IGWYBazTD1"
    b"lCfPxPzB44YHn7rA9sSSG0FhJYWBM2WAzgSBsqSxa9rRfOSfCc3NBy3P7Dm0E1StruNLjax1s4kn"
    b"86BwsaO00YzGE5wT+KkzDQQsHVaBCwTuZWoBl8kQW/6xFSjNzZN1GGMuLfBWuLCciLWPY2mOaFNw"
    b"cAWuPmCpT5mm/OB/N4wFdQVFpdiupS+VGkHtBIWF6TnDi58eU08FP/HdAarXw0QKV5qGi25xUw37"
    b"TL+rLK4qEZEGKdBThx5Zf4rtPtDClI5qYhduQoBKA1Q/ZfB8zv/xWcsDp0pqB6WVlKYp6FjHwChq"
    b"IAkgDBclPGcdtrbccsjxJyehnkA5619khv65JSvg3KXq8LN4AWpdo2S46DiSzJFAp/4MlDAf+rq5"
    b"n3QtvL2llguJL4OC+yl0jeVw8x5BJR2h8h25NxxzdEODrlrTuh1IJQhCwdQqcqfm5rGygqkWjGoY"
    b"VvDgc47RWCDiqKnWtXga2uKm9XyKRBuhc6XBDEr0yDaRfIvuhcBWjnrs12HWpiWkQHZjZCA4tRvw"
    b"+HnBsIaR9vekGz8YSBg7hRGCOHJLEDFAXRkOr1iOr8/a1X1GJPcRrFybj7G//Ltv07WJqi4QXvCq"
    b"QQPlFSKBxu2LkBcshQUQdDl++svFAq3gLxTQiR3XH3GYvMbqBeYwe/ggEhQEBEoSqYZM0XTuVlZQ"
    b"W3hxx1PNhTWIOGoBQc2n2mInjRLsW4elIeHMMhVP1KjHBqdbIZkAqUB2E1xleOKsYK/0h1NVxjN5"
    b"ZJPVpAFoIXFKEgQsj6BxYGtH5GpuOuqILqEAc3DdOfY7hBkXcN/2WiiN8MJ3SuCaQNBeaTHIZwEe"
    b"zbLzxgiz9JaXDPqWmMHL6N88/RPOj1RRjs2+4+hqRTGoPCw7Tzf8PahIsHowZKMD3dASB36x5sUW"
    b"AcPc8cizGiqNjNPZkN5lJagMdlx7Tl6ru6ltqebFbAP1yODqJRK8txCBQCWSYlzxyClHqRdmTwpH"
    b"KB1Z4OiHjoOrsLLhgZ4lvbOe/VyONNdtGfqJXw8lZy3sM4Yyl99gFzFCWpR42VQDG8E7JXDBlTKC"
    b"5jvfIuy8hLcwT5ezKJf5+Yw2Jlvt20o4rj5giKqCaqyxZlH2c853Bq0cinnLGyJ+4B0hh3uOfuDI"
    b"lCORfrFBUGrHwyc104nxUPH++uiM0VRqXF63zgOamc6mq2lW/h9bbNU6R5BFjV9IgQoF29uGR894"
    b"FF8KQaT8ffVDx2oE124JfvzbLa+6FTobaikQdk22kQ9rNsOaI6uuGVHj5oMo2g/Q5qFeXK3cpwgC"
    b"nBTN7m+KQo0buCIFcKYpB5uF8JeIN/tT/YsUbN/ub8ybn+ThNT4LHdetV9R7BXVp/Xs2OhDEkvVj"
    b"KSsHIlJV8f7Xa77rnRkHupa10LISOTqBIxTehj99xnF+xyJmZI32GrY5ILnBTXSrza11tw7qsUWX"
    b"tllwsfSPQnjCiZSC58/CzsRbjEQ6VkLYiB2bkeWaTccH3x/xhmsKQuVYOxqycihAqkVhylpHVRjE"
    b"tOT6LeMnkjR1EcE+AvIlN5XY95zLqZadBYHzkvDlFeAyULBtQOUWQa0diS4hfq3PSzi6m1cDae3+"
    b"mQXYyiyH4pL8gvf/M5ApyhSrRxKSrgIHprTE4wHv+7aQtZUeD3yl4OkXDWd2LMPCUUnHYAJPv1Bx"
    b"7GaPDC5a2i4ms/j0EN/+1VIUPbWYwgM3C26AaIS/eEhTGx55QVJqX8BKlGOzA1dtSW66JuCOW0Nu"
    b"3hpRvzjBaN/htHIgIIgEgzMaU/k3NLUlH9Rct1qzkigmulmfZlda0UT/l+TzuaVlXyp+NgUhp4R3"
    b"BYHwfR5XogDGilkAKOZU7VlzyLxN7BLa1+jmvHu4VS6eAUCBcEgcJ9Y0cVkyzC1Ge3ZNuhKyeiQm"
    b"TERDRffxRz3WJPEF3n5Tj2+7MebMtuKhx2rueVTz5Cm4MLE89HTBW69dVNBotwwurZ3DTZtkX3rP"
    b"X00tdT6nurQz7SUByEAwGhm+8qKfMXR0TfKaayR33hxw0zWKtU5NoHcwu0OqscNZ6ZVHCrprAUEo"
    b"2T2tqaYWpx3FRLOWVBztxZwdt4ZStaqul/aqbYyg9RPfCIJREjOzAMrDzFekAH7n24UbMMyjaMds"
    b"4LGct3HthzCXwh6xyBpmkW4SwFW9impUobXP2zubMauHI5SaNVAsMhCTW8wkx5UTIic4geD4DYp3"
    b"HlY89rzkF/844rEXYDiW9MXsjIFloS/tJGO9K4gUOrfoiV3s9Mv3XhCEgpMXHC/sWl570PJX31Jy"
    b"7IAhiSsYGxgbLBZTSmwl5/tjZhyTnmQzDNk9rcnHBl1ZmNZc29c8eFbNd79ozTa8iICxXxUcqEAu"
    b"qN8N2mblIg28YhzA6ZbwZ3j5bEc6h1SKTrc359S7VnQ4By1ajUOzsq/XbMdqotkKcvKJH2Wycihh"
    b"/WjiCZOWZQDK+s4hW3rM1JUaMy6xwylZNeT29T2+87opo4nj9LZECrXY/e2Fa2d0wjdgEsRYVOte"
    b"3WXiGV8UlVLy5DlFIh3fe92YE9EuwXSIHhWYae1ZyMbXEaxux05u7lLDRLJxPKS34aeB5RPNVWlF"
    b"J1hkSvvTwcsJn+aeut1uM3S7mQzSuADjqWHuilnBzsml4M/3ybdvQ9DpdIjjqOUW7KURqwZEkS3s"
    b"4FinIigLrBCsHEnpH4h9utTCG2ZkDWe9udS5893Ete8ldJpmkR1vu2rK9f2ax1/QHkl0+4Lm2RfW"
    b"a6LsdwiObhJetUV2pEO2GRNkgd9Frchwf00rN4KnzznefrTkNVulb2bVnvaFETgjfCGpuDh28uvT"
    b"pLeBYO1wSH8rQBtH15YcSnXzthenn5cwBfN7zDodkjRdcCWFmJNCZ3jAFeMAfufZZVawbaEmziKl"
    b"oNfrec1zC/dw8W0utp4AYmU5GucoKVi7KqOzFvmCjWmGMbjFUIbF1xaTewCFpqnSGdv8DaxFmndf"
    b"NeHFs4ZpJS4iIIkmGhW9lODwBnJrBdHvItIM1YsJV2PSjZhkI0LFajmTbJ5ZSsH5XDEa1bzn+JRE"
    b"Wq9olqbPzyuCKQWmnMUviw00r/I0yi0krGwqVg8FBBiOpzWqPVjrZTKr2VdhGNHr95rpqQutNQ0T"
    b"2FcEfUZwRQpgZ/TdeTnYzluxXGth4jgmS7OlOgFLceHF6rAaGU6sWVaOZsQd1RSbXPMedo5Azq1B"
    b"oximdpiiWexZUNo0lxrtuHk1p+8KdqZyEbXP0Os0Iji0RnB4HdlNQSlkEvsBEWGAyAJQgrAXkB6K"
    b"idYjZLhoCRaAUoJT44BbVwsOZzXGLIQ7w0q8+fft37Ouamdb0GarpDtzU91VyfphyfVrFb3QLtK/"
    b"JvW8nBpIIej3e0RRtLzd5owgsYCCr9QCSJoJIbZt1tvzgZqbEd4VBGG4lJpcdNOziNbB4Z7h4GFF"
    b"mIq5Yrl24cnsE34ThFrtqHMxVwDmiuDNcCoNr9+YsDti4fOjELW1QnBkHdnP/IwgHCJNIY69VRAO"
    b"mShkokCCDCXRSkByICJaCRHK9wBUVmBKw5u3CpRrupib4tX8fjTofHFfy6RalkCoeYUPR9aHa48Y"
    b"DmT7zy5axlTb65ukCZ1O1sQvYlH/AKySuMYC6AD0y5BCLw8EiYVQ5qZsn493zhEEAd1uB4RsaEut"
    b"vb9AdueYwO5UcuGFiny39kMSZoqzNI9n1kDpmklkXglMMfO5CyWYf20dx5KSpMypkMj1HsHRddRa"
    b"17eLzfFlhexkiKAZAyOBUCG7kZ+L1NynihXxekR6MCLoBkxqyQGZs5lq325rxfz9Z/drK3yePweg"
    b"xNySLpSgFa0LT3gZXTCcegkGpZyDUMuT1sQSGqiUot/vI5Vq/dLiDzz407iBQKBfBgq+NA7Qdtvt"
    b"ClqbmNDCU7MsoyhL8sUk5yWVbRuyc2XIczsBajwmXQ/pH4kIIuHHuc1atGyrCmkXw5pMQ8wMVMsC"
    b"mIWyKGvZ6kuCIyuoRPkdP2v6aO5HpCmEoccAGnRKIBBZiKy0ZxHNsDYpUKkijiUr6wEro9LPlwJE"
    b"AyXMXZEQmMLhjPCE1Jnvbwif88xIejxBBJJibNl9saYcwWOTlN1a7UfWLgkEdbodP1h6jrSJpbW2"
    b"SnhKmBJOK9zLEIIuNyHEzcntohloMJsVcDHWClJJet0uSqmLGizm1OhmY0+04PG8Q2Ulo1MlO0/m"
    b"lBOH6oSoTCGagQ1cJh3U5ULoM6jazSZvZDErtx4lXOvOLVT7RkQYIjsdX9ZrnK1ojQJX3XgxM0g0"
    b"lEjhEIFg5USf3vWbvjdwbq0WD+Y0/t7aIGSLUickqFAQdhVBN2S657jwVMlk25CLiEcmCbUV866p"
    b"BcKy/BFFEd1eb0EmbxXQliyA8vRwG4C9Yhdg28GNW0pp5uhqC093DqI4ppN19r2SaK2/73zVVvDM"
    b"KGIQJKAgH9bsPDFm9FIBcUC0HqKyxeiWJbfgvIl1eqYELV+rFNENx4gOriKjuNXFu7gV0ekggqBl"
    b"Tj04MRsXKOMAmUUXcRxEoFDdlOjICsGh1WabNR/NfVjt/Aii+TZszL3wOz7sBsRbMU4G7DxVsPv0"
    b"lHpqiGPFGZvyYq4wrYRhmQvYCKvJvPzB1S0FaQnfj4VpiCBSzDOBK1IA4RzUTbfiTMtb3QVLQc3C"
    b"N9DpdC6KSmlt1tnUmWGleK7okHQDEI6qsOw+l3P+oSH5wBBsRoTrISr2M/vabsjUPiOYdd3QdCoH"
    b"Rw8SX33E09nDGKRcOr5NxAkiTReNPq3OGjdDqxSoXoQIFyvmAJHGPmiUkvj6g6iVzpKQnWVhmWZR"
    b"jRDIQBB0FMnBxA+QOlVz5t4RgxdL6sohA0nUTXh8nFAYgW2OwVnEj2KehYA/pDLNslZAuZwlzJhY"
    b"ToklPOCKgaCFxFog0FKL9qKhqX0FSs2xgSVmC0tBPsYJnhqmuCwjiiXWOarSMjpfc+7BERe+MqE2"
    b"EK5HBD3lU7LGJVoLum5lAw5Er0N8y7XIIGiipAARRYtIVEpkt9OMg1m2TXOFaOA3ESlkL17QdIVA"
    b"9bzlAIlMI6Ibjy44hU02YKpW66IQqFgQrYXEBzKKieDsPWPOPTxhvKuptX/fNAsYyYxnx4E/Jrch"
    b"49i58BebPAgDv7aXnPezXBtwcvYhMApx5eVgK1pSa4EagNjfOcOyqU2TxB+o3ApKXFv4VmCsJ3o+"
    b"n2dk3WgRJ2hHOTHsPZdz7r4hu88VfqhCJ0CFYq4Eup5lKgLCkPDGawn6qe/0paFqx+k8QBJpimhO"
    b"41jg/IsmU1pAihMC1Y0QSXMecKCQ3c7CL2tLeHiF4PjWvHjvNPjji8Vc+EE3pNYB574y4fQ9Q/Ze"
    b"qigLOy+SIQVpN+bRYcigks1soJkFEEsWAATdy1jXi3yF8DveBXJmAZy70nKw74pYSE9Y7xYueRSf"
    b"a5WtGoy91+1SViW61vNCyJISOMi14MHzETdcHRIEhS+MCNc0UzryoaEc54xOVaRrAWlXIgMQxvqZ"
    b"goFvKpVHDxFdcwQ3Hc9vygEiSnDK+3vR7cyFLBAtnRXzv3CtSFooierHvrkkTZFxtHhtZ6HWRDdf"
    b"hR1OYG9MXfkHVAoIodKC3edqpns5urTzQy795FYfd0SxZEzAgxckdXMohZ4P0GjTwx1xEtPpdC7T"
    b"a3EJnWh2v50VhS5PCXyZvoCl4RBu3uw4T/9meW5LGVwTP4RRSLfTYW8wmCuNFc3QR4/kUhnLExcc"
    b"JzcDDqcSXZsmnZ2NOvc7vaoM+dgSRIKkK8kyQaj8jIGg2yV+1U0etNLacwFm7J0wRCYpIpTIOF50"
    b"386Du4Yu3WQBvk9fzNm2Ko1wmUb2Mj95xCwoUa6qkd2U+FUnKO95wn8vBUXt29rycY2pF+5FNYGm"
    b"VE1bu4Q4DbhvW3Fy4KitW0wIawXN4DdUt9tDSXUxj22/EZhBDw0hRCohrJpFQldiAdrmf1YNXIKx"
    b"5h506ewe0dLcLMvI84KyLOZ7zDccOYpSY4VBS8s9Z0K+60iAkPW8WONo3ruxHEaDqS3V1DKNBd2+"
    b"RK4HpNdeheoluL3tfR0Vnhhiog4EgkAFyFA07quVYFmLiAI/61/IJi70v2Nrh806qF6HRV66gDTd"
    b"eEJ4sI8+skH10Bn29hyjoaWq/brMMwvpx5/JBneQUiACQUHI3WcU48pSWkPtwDSjc1q9H2RZSpLE"
    b"jY0S+1I+sdRcPtuPpgn8XNNscOV9Ac0Zf845MYs2XcsFLPWyX4IpDiClDwhrXTcMIz8AUVtNKBxO"
    b"+Ud9bCfgDZsh62FJXfsClBDC59+tG5+BKXXhOF8YJiT0t9b9bF9t5mlfuwvp8edqRo+9xMbRjJWr"
    b"1lg5tkW83kfFIcJpZD5E2Y1m7o+gzism56bsvjhidGbKuW3Hbe9a40hqsWL5RFJXa1xZUK30efHs"
    b"WcqRnc8GEPjJ5FJ5wUvljZOU/iOOFE9NIp4bePNfGUdpDFo4nFDzwY4eZV2U3feZ6aUVn9VnXDMh"
    b"xFcCm4/Le4CXsQCuPSlslm8vjml1OGRrEsgyLcRLIU5iOlnGcDhC6xpnDWrGrxcQCMFeqXhikPC2"
    b"1Sn1jBgqG3KGdY1cBVo7ihKKyk/UzMOaejom7iSLXG52xIrzE8sfezbn/MNjbnxhm7MPnqK/kdA7"
    b"1KN3dINotYNKAz+xezBicm7C7gtDds8VTAY1Wjseynt0b6o5ckAta/psI1Y140HO+aFF545AQexH"
    b"GBAo5oIXTYqJ8N8Thjx0NmJiPLW9bvx/bf2hD1IopAro9nqEYXhJA77guFw8s71lARzyz6AA8xEx"
    b"c+E36c4lNeUSX88WyDrCMPQndBnv460A7RzSCbRzVA4e3o15dS8iFvmcEOec84tTOcrKUlY+JjCW"
    b"5kAJR5XnuDSYByAzCNc5MGXNi2cLHt+LOBjXrLqaYVkzOjdGfeW0J3hGAVVhqKcaU1m0dk1BUnC+"
    b"DHlwJ+CW0wXu1ckCFZq5GgHO1hSjAm0clfUfhYFQC+II4sTPOw5lM1CjMf+niojH9hTatYK/+Tgd"
    b"gXaWJJSEQdDMTRYXrTYXxYALRXBiEQQ6JS5HML+8AggpYTY8aU4MWVS2LhrBM/9D0eTqFl37o02c"
    b"syRpSlVX87/1ASGN+YMXx4qHd1Ne262otKGqHVXly7yzCeKOhszBwsxq27Tyumh+Qw7vwqqpZud8"
    b"yb3DmF0T8NrVklf3p2TaUDRnHhlTU5YNnN0QVkc24MFJxv3DhJ1KMtyr0bVBBe2tJMFpnNHYuon0"
    b"GqhCSO++qga1lBbCQMwtg3WKuy+EnM+hsqAR88xotsxSSbIs8+P2i4IgCFBBsDwOd78qNBHnnBE0"
    b"+xDiZYGgy6PEZoEzz/yLQCDnyJSYExFmN+Wc82faVDW26UkWQpCmKWVRUhT57DAjnw1YQdlU/D5/"
    b"NoWy4lg4RTkNeAq5EE3hpXlX2wyWkq4Zuy6M79MP44VtbO7xqq7jYGR5Lg85WUScnAa8Z31IJprD"
    b"lpomDdvgGQMT8onBCk8WMUrC8bRiK5NNsCWWdpwrCkRH4YxCNtO+/BkH3vQrJVCB/xpAG8E0Vzy2"
    b"nXDXdkBhfEeRtmJpj4EgSVKi0ANZxhlMZVBGE4ahr7e06Uqz+YwtLrltLMCcX3bFFsAYv83sIhZw"
    b"8+GQrkVaWLy0MYa68idZzX/e/KNszrir6spP1WgsgAaE8dWyl4qA3z+/yqv7Ma9fnbCqCqrK+MBw"
    b"NkWjGaQghI/g9bgCFHY6RXVnE5q8MsZpwPe+d4uD+iR3n664exhz927Mikt488p47iqscRgLtRX8"
    b"0SDjsSLgeFbzpn7BnVcr3vDmLVSgFsQOwJkam+fIrIvOtZ/0oWapnh8EMVOENJIkccDpMuFzFxIe"
    b"HYSMjfQtZc1GsC2rGgSBJ9nsI4UaY7DWopRqKQJz4QvR2ohzeHuWAVyhAni276KMKeaQ4WLEy2yX"
    b"aevPCdK1nheILn47RxxFZFnKZDxZgEKzwR0NbXWI4r5Rh3M65o3rU27oTomqkmlu0PWiz0AIEM5S"
    b"D0tcFeOKHCMjVJYt7lvCgRNdXveWAySfOckRWfCJ3YxCN5BBk+xos8x/fXVS8O7VCdccCnjV2w+x"
    b"uhl7azbz/dZhhmOoK2xlKfZKED4ApDlpTEjfEdzvhhgVc+8g4UvnI04XvnW8sr6n0LTed7b7O1mH"
    b"YKmqujD6zjlqrTHGEAQhYRT52FK0Tsxu0r4ZGCSEWBoi9VUpgNZAqcFR+pkriKhp55pRvHGWujaU"
    b"lZ6b+6Wdf3GAQJZ1KMsKXdWeuzY7NlAuyBO5gZPTgJ2qxzP9iDduTNlaLZhOaorCLM0vLAYVJq9x"
    b"lcbqITKKYFbtA4SpOXxtSjVawz20x3sZo2t/OolrhqDMqF3SOe5IpqyljquPBNxwxzobB0KcMY3d"
    b"87OSbVlhhmNkJDC5oRhU4GYWwKd83W5Ap5vwXB7zhdMRz4wUU70QfGW9+5v5/lmgnaQxSZLsWze3"
    b"bxU9Za+uvZuNkrQpa/s8UyQJLgz9qFwpNEqO3cvkAZdUgCyM0eMKZ91pgSitIelLw2YUcC4HaQ2T"
    b"0RAVRAjkYrJFg9w4d2krEChFt9NhUPtj2+x8Vy2w+DYN4IHdmBcmijvWI+5cK+glOcOxL6bgLPle"
    b"iZ5WSOOPdrPjKWql74dbFBWuKhC15vjVEZsb65x4oeTUsxP2zmnKyvjytPEgV5Yo7jgecOzalINH"
    b"YtKuwg0nuChARGHDKgI9GOMqDUFINa6pS42UPrVNIsnaSshQpfz+mYgHdwJGtaAygrIRfG1Au33C"
    b"d57l08k6i+rnJYQ/W1XZmH2LoKgqKmNwgYIgJL36BDaOsZMKGYV7TslnXu7cwEsqwLHNNap6ghM8"
    b"HATqrLX6RFJVvPFAwDNjR60NxWiACGPitIMKwjl4+DINbdAckR4nJUWe+8JF86CzsuqsENIQkznv"
    b"Aj57VnFyEvL2AwHH16aMhhV56SiGBXpaEjYMYb039BU/o/0gaLsgZGSR4rprM646knDudMnTT455"
    b"9PkKJR03n4i4/touGwdDwlgsZgs0PkKUNSIMvNsa53NzXIwqdOWxjW6qSHoxX5mmfP5cxEtTSWUW"
    b"O76emX3XardoUcSyLLtEsadxtmL/936+cKk1eTVFI5BpSrC2xsab3kShLTJUxGn8aBAEp15uSNAl"
    b"FWBnPGE9cTghnlKB/EwYqZ8qJxVvXIt4/mDIZ097n1hVBdOqQsUJSZr5o89ZFDQuNmPOB4Sdjj9g"
    b"0hifprgZSbIhNMzOD2pOlXEKnh6FnC8Vr16NeHV3QuByTGWoc0M4O5hpWmLUCBkGF/EZbUNwiYTj"
    b"qsMRLlzlY89oru3Bj9wq6Hebxoq6yfKsB6SQwrfKG4fJS6gNIvS5UDmsccYShoodlXHXmYzHBwET"
    b"LagMlHPBi8UJ5G454gcIo5Asy1p9bW2gVbSCfu/ra22ZlhPKWuMChYhC6HQ49P7vILjmOvILu2Qr"
    b"KzqKk//y1AvnhzccXLkyBbjmo0/wxM9czw2bKh+V7peSTviu8V55Qgyn/PCxLltJyKdfspzOPY5d"
    b"5RNGZUGUZsRJhpRq6ZTRZV1wRM0Dj8ejJWjbzpkGTZPFrKHGNROvSsEfn094YhhyWyfiunSKKS0y"
    b"Eh6qdRabV00xq8XMafEKnfUUN+EcY0JKYRHWN23ODpf06dPsOPLmszGYYjYZ3AdWdW4Z2ZAn6w6P"
    b"7yTsVT66L81igEVt/Ukgxrl5sYfWBhHSbwil1HLcJ9r9iR5jNtaSFwV5WWKak1GIIuITJzjwnd9J"
    b"fMcdXNgZEMQRndX+58Mo/PfXH1rjimMAgDQQbE8dI6O+sBXzTzu96J+Oh/WK2B3zvtWMW/sJnzyt"
    b"+NK5mr3KUVtNORlSlQVJ1iGKEj+qbT9U2WhzlmWUVdmaMCoaNHcBLlsrFuRbB7oZK1fZgN2yy0ud"
    b"mNU9x8qKRcgGBy9rpGrQQbuPNtYKMASSUPp83Tt36ytwUiBmSiAaFyKFT18rjYw806e2gkd2Iz45"
    b"Tjhb+7y+bkx+baB2jeDt4qCMGdLnZq7SOZIkJomTlvBbDGAEQigsjqIsmRYF2jkf6AYh4dYWq299"
    b"K723vZ260+PCBS/83tbmc3Ga/pNc16f7IqSq8ssqwGW5Iv+/u3b479+6SUc5J4R4MFRyWyr5ulq7"
    b"fjGt6aG5fSPg+vWYwgqGpfU71hrKsqTWGqUkUqqLhjTTEEmFEM2ZOBf3vSxYYGJ+5pB1okVUFgx1"
    b"wPN7iigQHOr7U3JtbfzRqUIiZn0FM+audXPyZ9np8AePag5uRHz77SmBsP7sgFYZXLRcl6k0zmmC"
    b"SDI0Af/1kZDffyLgfKkojPAflibY88LXzs2Fj1s0fM1S6SDw9O4gUAtyr5zl9T6qL3XNaDJlWlUY"
    b"pSCMUKtrrL3lrRz54AcJXvs6RqWmnBZk/R4rBzYfTtL0769Hvd83tsYBv3Fo88oVAODHb15lI5UA"
    b"JlPca5S8L4zUQSXl0bqyYT2tOBhY7jgQc6gbMawsk2bYk6k1ZVlirUMphVKyFcT4pQ2CwANIdb1P"
    b"PRadpW3+5ezsHzc/cwDGJTx5TjEqBEf6lizwM/7k7Ezg2YcUyE6E7mecJeZLz1vuedov0KGDMb31"
    b"mCSTKDxAP2eSNzdmdQ2B4NlRyG/dF/H5pxXDUlAaP8qutP5Dz4Q/U1gn97XMLNim3U6XNF3UGYT0"
    b"ZxkLoaitYTzNmRSFP/MnCBFZh96rX8ORH/0g/Xe+i4mKGA8nhHHMysGN07311X8TJ/E/+KnNtc99"
    b"aTDACcG/3Vp7ORG/DETUuqZ/70aME3RDy24VHogk36Vr9zN5bt9Q5FaBIO6kjIKUz523fPpUyZnc"
    b"UDk/OUsEqokPUl9naLXv13XN7u4uRutlO9BqL5t17s5GzDbH/RFKRyStnzkoHa86oPnBWyquXzVI"
    b"5cfFSCnRYciOC3niPNzzbM1DJ2t2x/6sQuMgCASHVwWvOR7w2hOSa1ccK7ZG6bqpsVvyWnPXmYD/"
    b"9EjIyV1J7cTc5FcNo8e0GE+Olq+fgSOt9C6KYlZXV1ENguTnCEh/SmpRMC3KRvAKEcZkVx1n693v"
    b"oXPn65k4yXQ8RoYB2Wp/lPW7vxemyb/MkuiL42mpXVmBUvyHI1t/qmy/KgUAOP23bmFqYCOCwDpk"
    b"HB6zhp+oSvfT06m5oSgtSoVE3YxTOuIPT1fcdb5kr3bUzmEQyDBs4oPYH2vWxAeT8ZjhcLQk/Hkk"
    b"4OYxUVNzcahmvm4g/NCosBnQFCnH8b7ju2+sueOoo3CK56chj55XPHyy5tS2xhjLodRyU09zbVQy"
    b"LeDpMuLJsWKnVsSx4sSW4rbjipvXDcezCmMtn3xK8odPKbanM6GLpZxeW9eiUIpLwDeLS0rBysoq"
    b"SZo0bV2+I6koKyZFgbbezxOEhBubbL3lbWy87e1UnR7D0dgfSbvSrdOV3hfiLP1IlET/tSzLSSAl"
    b"TilcUfJbRw5+VXL9qhVgdo3/3q1YQAmB2Doi3Pnzt2ntfqYs3Y9Op3arrC1hFBGkHR4vJH/wUs7D"
    b"uxVT65qypyCIE5IsIwhDz4a1ht3dXcpZQDgTfgtSmJeg2vMGm8FKYTM0KpKOSMJK7Lhhw7KTw/kx"
    b"BM5ytOu4bkVzTa9mQ9aEdY3J/bQOQkWhAs6ZkOfykGcnIWcLTxU72PMW55kdQa5ZSu+09UMhzZw4"
    b"JZaymmWLtiglp52Mlf7K/NDKSmsmeUGpjYcUgwDV7bH22js48O3vRR44wmg8odSauJcRr/W/EnXS"
    b"XwyT6N8VRXk2jkLe31vnk6Nd/o8D61ckzytWAICTf/tONkONaXB3GSSR0eYdtRYfznPzHdOpyYwR"
    b"JGmCTjLu3jN88tSE58YVVXOErBWKKEmJ0xSlAvKyYG9vD3PZ837ap5Qteuj9zCG3GD/bDKESONYi"
    b"w51bFa9er7mqZ+gogzOauqn968pRjAyywe6jSCJDydgqnpsE3L8bc992zMT4yL1ugTre1y/vei4B"
    b"3O4fNRMEAWvrawRhRG0MeVFS1DVWSk9nT1N619/EwW9/L9kNNzOZ1hR5gcpi0vXeqbjf+Q2VxL/0"
    b"1NMPPH71tbcRColxjn/3MoHe11wBZteFv/NtrEaaqVFIB1ZEK9by/VXFz+W5+bbJ1ConFFknYxyk"
    b"fO58zmfPDDlX1NTWoQFUSJxmxEnCaDJmPBkvyttznt9yjjCfJyhdYwlE4w6a2KCZRbgeW951rOTN"
    b"R0oOdGuwFq0ttpkroCtLMTBNGddPJo0TiVWKFyYhn3kh5gtnPHNHN37e5/V+DI2Zp3UXC/+ioFYK"
    b"pBD0+n3iNCUvK/KywoimRT2MSI8c48A7383K615PYSST4QgRBKRrvWGy2v29MIv/ZXdl5Yt7w4Hx"
    b"T+74rSN/NsF/TRRgdm3/3TdRWksmFcqBFuFV1oi/XJTur05yd31RWGQQkXW6nDaKT50ZcteFAQNt"
    b"fK4MqCgmiCLG0wl1XbcWdB/3uT09sylXLs4fEHOX4GMDyALH1auGN1+tueOqmrWkxhU1uvQj4co9"
    b"TaAEUaYQWcDpPOSLL0R8+aWAU2NBuUTbEg2XoRG+W56XemmWdtOEKiRRHJNkKUWlqf2oEEQYEW9s"
    b"cuDb3szGW96BznoM9vwg7nS1W6ervc8FWfKRKI3+r6IsJyoMvAuuDb9+4qvz8193BZhdF/72W7E4"
    b"AgKmUorMBq/RVv5sUdoPjCZ2qywhjhKCrMuTheETZ7Z5dDAmt9abU9EEVM0gaotdRhLbXclNgDCj"
    b"kvsZRLPg0M8jjqSbu4UkgGOrlm+71nLHcc1mUMC4pNqrsWnEqTrmT54PuPdFxfmpnKN4s8pd7Tww"
    b"ZZxrBXqLKF+0FaDVtTuL7oWQyDAEpbBKQRgSdPts3PZaDr/9PagDR9kbjimrkriXka31H0p62S+q"
    b"OP6topieU2HI7ce3eOilC/zasT89un9FFADg0b/xFg4mEdo5lAyRKoisU++oa/nzk6l933Css1oL"
    b"0qyLS7vcP5zw6TPneH4yoWoCKu0s1rnmA1yjCMvtaG23sJimMTuBw4+k9XGBtwheMeLAcbAPt19l"
    b"ePVGznSo+dLpiAdPS3ZzOT/AWTvRgnFFg+jNKphycScXk6NbDJ0GkFIKEah5ZC+TlP51N3LkHe8l"
    b"u+4WxnnNZDwhSCKy9f6L6Ur3N8Is/qUnH3/yyauvuxbjDBLBr1/759/xX3cFmF0v/tx7ObSasTcp"
    b"EQSoKFmpa/EDRel+bjixrx/nViEiOlmXaRDwhe0dvnD2HOfLskHQGqvgbLPwbVD50qNTRMN/lC2O"
    b"38IiMI8TFMLP9Y0c06JmXLp5V46ZjyES8+9tg+W7WbAnxGXM/YycIRet5yrwPj5o/PzhYxx+y7ez"
    b"9po3ULiA8cgPCExWe4N0pfufw07yL3sb63cNdy6Y2fylX77ma7fjv2EKMLvO/t3vo6IkJcPWEhnF"
    b"xystf2Ja8NODib1uWlgC5XvezxjHp8+e4f7tc4x07ZUAi3EWO7MKs0aIJSZ6K/ES7YOpZsMXxVLa"
    b"OBvI6JyjqKqltjXLoj/Pzs5OZnae7yW2+xzn8ZxvIRryv/S73h9lHxCvbnDwzrdw4A3vxCR9BoMR"
    b"xjnSlU6VrPY+G3bTj0Sd9A+KfDpVYYB1DoXjl677+gn/G6IAc0X4Oz+McxYhIoK1TJQ73F7W8mcn"
    b"ufvAcKo3ixqSKCPKujydT/n0mZM8MbpAabUPuvYpwmJSyeyatU214oJ54++CUyiYTeX21PKyqhY9"
    b"+csn5Xpz71qNoyzzMRepqZzvfOEZoYgghCAg6PQ4cMvruOqt70NtHmVvMKKsSqJO5rK1/kNJP/vf"
    b"VSf+9+PJ5EKYJTz76INc+6rb+aUbNr4hcvmGKQDAVz70Q6zHfSwGTERtg9i5+J21UR8eF+a9g0mV"
    b"aQNZ2sXFGQ8ML/CFc8/y0nRA7QzaWYxrjpZxtgkS3bJg5qrQiE3MxNecWEZzVl/T6FnV9ZyZ5OYV"
    b"u9Ysn7Z9WRJ6M1qmJXihFEJ5wcs4Ye34jVz9xvfQu+42BnnFeDJBJRGd1f4LSb/z62En/jfPvfjM"
    b"00dOXA1xgNOGX7z5z5fWfVMrwOx67EM/yYa4ijEXEMQIla1qq74/L93fHE6rO4d5pRyKLOuTB4q7"
    b"t1/krgvPsl2O0dgmLmisQfMfF9uC+TeLmf2Lhmvf2OGo6rrBFVqzedx+oc++blHim8heCNXs+oWf"
    b"720d45o73sXWLa9nQsDeeAKBorva20tXuv8p7CQf7a9t3L09PG9EFOCM5V/e/o0V/KUe7xt+PfGz"
    b"f5eintBJ1sAGOJkcr2v1E9PK/vRgWlw3KSsCFZFlK2zbmj8+/xQP7T7P2ORzl+AtQmMNLjG0YtHM"
    b"vI+xLGYNLPV8lEu78ZmlghRL3HvZEryQTXQvQ9KVDa561Zs4/tp3YrMVdkcjaudIV3pld6X/R1En"
    b"+0jcTf9wWIxzEQV+1oHO+eibj71iMnhFFWB2PfGhf4gvFyWY4CpBNbi9qvnQpKw+MMjzjbw2JFGH"
    b"NOtzshjw+XNf4anxSQpbNdbAzC3BIltYPnhpPgPgEhZgueOjBT/NjULTEiMW5VopFaLp/AiSHoev"
    b"u51r73gP8cYxBpOcXNfEndR1VvsPZL3ex+JO8tuDfLwdpDHTh3fJXrvOP3/DleH2X4/rm0IBAL78"
    b"V/8h/WAV7TSSGEcvNtq+q6rNh0dl+d5hmafaSrJkDREmPDo+yRcv3M+p/AwavbAG2EV8sL+hUeyX"
    b"taOe9TPsV4I5I0c0pn6mAEGz8wNUmLBx+Hque+17WLvqFkalZlwUBElMd7X/fNbv/XrUSX75+XOn"
    b"nzl8+CAujkBr/tnbX3nBt5bkm+u6+6f/vxyQV7HnLiCsxLps1Rh+oDTm54ZV+fpRUUtLQDdZowoE"
    b"9+09zD0797Nb7/o2KmewmIUyNIEi+0y6n/bhqKt6kU0sR5EevWsEL2XQsHQChArprx3lutveyeHr"
    b"v43CKQaTMSJQZP3+bnel9/Gkm3302JGte5+9cN7KKMBay//8nlfGz7/c9U2nALPr7p/619SiJLFd"
    b"EBprV48bJ35yWpufHuT5teOqJlAp3WyVHTvkrp27eHTwFSZm3MQHeq4M7pLxwUIB5rx54eb0NTEX"
    b"vN/tUnhzn2YbnLj+TZy4+e24eIW9qQ9Ms2637PS7n0o72Uc63e4nR/W0CNLITzsX8I+/68ArvaSX"
    b"vL5pFWB23fXjv4lzFqlitDoihB3fXmn3oUlVfWBY5BuFNsRhhyTp8GL1El/e/gLPTZ6idIWPD/CK"
    b"4GbWoJ0tWEddV/OBF7NATwrpfb4Mmp0fEEVdjhy7netveQ/JylH2phNyXZN0Mttd6d+fdNKPxmn6"
    b"u9N6vBNlCedPbXP4xEH+++//+gI5f97rm14BAP7rj/0am+EW2tVIYmqXxVjeVWn78+O6eM+wyNPa"
    b"WdK4j4wUT04f5Z6dP+Zs/iKaGoPBtlwCTW3BOktdV/PRbr6Hzh86IYRCiIAgSNjavJEbb3oP6wdu"
    b"YVRrxtWUMIro9fvPZd3er4RZ8qun9156bn3zACKJcLXmf/zxw6/0sn1V17eEAsyuP/iR3+N49zrO"
    b"5adRBBjiNWfdDxbGfGhQ5ncOq1w6KehkK1Sy5uG9u3ho94sM6u0mR5gpgmla0xoFmKd5EimCRgEC"
    b"VnrHuPHad3H02BsoCRkWUwgE3V53p9vr/U7aST9209GD9z9w9rR1ocRZy//w00de6WW6outbSgFm"
    b"1yd/9LMUtqAje8SE5EKe0Jafmtb1XxnWk2vGtkCqmE66wkBv88DO53h6+ABTM8Ki8cCyxTrTuICW"
    b"zxcBWbzBtcfezPUn3oEIVxjkU7RwJFmn6PS6n8w66Uc63d6nhvWwVFGItRYn4R/8zLfGrm9f35IK"
    b"MLs+8aNfxDiNEil7LpJdIV+rnf3QxJQ/tFeNN3JriMMeaZJyOn+K+7Y/wanJU2hX4bAYW1Prao7l"
    b"hyrj2OarueXq76DbO86wyClMRZykNuv070my7GNplnx8aEa7cZpQjCqy1Yj/9sOHXuml+DNf39IK"
    b"APBbH/gkK/Ig2lUEIsLIMEbKby+d+fCwLt4zLPO0do407qACy7Pj+3h09wtsF6eoTEFtKgIVc6B/"
    b"LTcf+3a21m9lWlsm9ZQgjMk6vWeyrPMrcZz+6pnyzMn13gZhFqBLw3/7333rCn52XVYBfvfffgTw"
    b"R5IFkZ9IYfViCMTsyLjv/cDPvtLPAMB/+JF7uCG6kRfqFwhURKWCNWPFD5Za/9ygnN4xrCfSSUkn"
    b"6aCZciZ/iqE5hxGOfnqY9f51GBkyrnI/xjXpbmed3m8nafKxW49tPXD/mbNOhj6f/3v/r2/OlO7P"
    b"cv2pCiCVJIxCjr1qixcePttU1wTGGKQI5/N1jPZ1+B/4sb/O7/3OryyNjsValJLzoottDqVuzx3+"
    b"nh/5qa/JA/32Bx+j0BM60RoRCVPrTmjjfjI35V8Z6PG1E5NjpSQOY1QUYBWUtmaqc5x0pEk376T9"
    b"P4yT9COdbOWPBma3VFGAsxaJ5G/9k2/utO5Kr8sqwMd/8yM4HEopEcWRP0TMWKT0BXJrcUqGGOcp"
    b"GtO9kigNCKJmPq9Qc2XBOaRXACEQzSg264QT7TL+/JAKaz1qp7Wdz7n9ob98ZQry7z/4LBaNJGWn"
    b"rsRKkL22duZnJqb4/qnND+W2FjUaK0EqRRRGVRIn9yRJ9rE07vznPTvYi+IMXRQEWcrP/7NvTH3+"
    b"G31dtjs4CNRMAfBCM8I5izUgpXJSCLQ1s2Zeumupm7kF/BmCAimbAw1nlK2GZQNIKYWzzRC8lxth"
    b"8We8fuQ3r+Gjf/F+VoMemTQOx30o+d90guy3E5f+xdq5bzPYTSuwBJyWgfqvURj/xpny7HMqCOnF"
    b"W5gq5+f/xStXqftGXP9/aCZ3IjpogisAAAAASUVORK5CYII="
)


def load_embedded_icon(b64_data=ICON_B64):
    """Decode the embedded base64 PNG into a GdkPixbuf."""
    try:
        raw = base64.b64decode(b64_data)
        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
        loader.write(raw)
        loader.close()
        return loader.get_pixbuf()
    except Exception:
        return None


CACHE_MAX_AGE_DAYS = 30
IGNORED_INSTALL_DIRS = {"modules", "appman", "am"}

TOOLBAR_ICON_SIZE = Gtk.IconSize.register("agouti-toolbar-24", 24, 24)
APP_WINDOW_ICON_CANDIDATES = (
    "agouti-manager",
    "appimagekit-app-outlet",
    "application-x-appimage",
    "appimage",
    "package-x-generic",
    "application-x-executable",
    "system-run",
)
INSTALLED_TOGGLE_ICON_CANDIDATES = (
    "system-os-install",
    "install",
    "AppImage",
    "appimagekit-AppImage",
    "appimagekit-appimage",
    "package-x-generic",
    "emblem-default",
)
UPGRADE_BUTTON_ICON_CANDIDATES = (
    "distro-upgrade",
    "system-upgrade",
    "software-update-available",
    "system-software-update",
    "emblem-synchronizing",
    "view-refresh",
)
UNDO_BUTTON_ICON_CANDIDATES = (
    "edit-undo",
    "undo",
    "go-previous",
    "view-restore",
)
SETTINGS_ICON_CANDIDATES = (
    "preferences-system",
    "emblem-system",
    "configure",
    "gtk-preferences",
)
ABOUT_ICON_CANDIDATES = (
    "dialog-information",
    "help-about",
    "info",
    "gtk-about",
)

CLI_BASIC_CATEGORIES = [
    "Internet",
    "Audio",
    "Video",
    "Graphics",
    "Office",
    "Games",
    "Development",
    "System",
    "Utilities",
    "Uncategorized",
]

BORDERLESS_CSS = """
button, togglebutton {
    border: none;
    border-width: 0;
    background-image: none;
    box-shadow: none;
    outline: none;
}
button:hover, togglebutton:hover,
button:active, togglebutton:active,
button:checked, togglebutton:checked {
    border: none;
    border-width: 0;
    box-shadow: none;
}
frame > border,
paned > separator,
entry {
    border-width: 0;
    box-shadow: none;
}
"""

PKG_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._+-]{0,63}$")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
PROMPT_CUE_RE = re.compile(
    r"(\[[yYnN/]+\]|\([yYnN/]+\)|\b(enter|select|choose|password|sudo|type\s+\d+|press|remove|delete|confirm)\b|[?:]\s*$)",
    re.I,
)
VERSION_RE = re.compile(r'APP_VERSION\s*=\s*["\x27]([^"\x27]+)["\x27]')


def non_interactive_env():
    env = os.environ.copy()
    env["TERM"] = "xterm-256color"
    env["PAGER"] = "cat"
    env["LESS"] = "-R"
    env["MANPAGER"] = "cat"
    local_bin = os.path.expanduser("~/.local/bin")
    path_parts = [p for p in env.get("PATH", "").split(os.pathsep) if p]
    if local_bin not in path_parts:
        path_parts.insert(0, local_bin)
    env["PATH"] = os.pathsep.join(path_parts)
    return env


def decode_cli_bytes(raw_bytes):
    if not raw_bytes:
        return ""
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode("cp1252", errors="replace")


def resolve_icon_name(candidates):
    theme = Gtk.IconTheme.get_default()
    for name in candidates:
        if theme.has_icon(name):
            return name
    return None


def _parse_version_tuple(ver_str):
    parts = []
    for tok in re.findall(r"\d+", str(ver_str or "")):
        parts.append(int(tok))
    return tuple(parts)


def _normalize_raw_script_url(url):
    u = (url or "").strip()
    if not u:
        return GITHUB_SCRIPT_RAW_URL
    m = re.match(r"^https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$", u)
    if m:
        owner, repo, branch, path = m.groups()
        return f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    return u


def check_remote_script_update(current_version=APP_VERSION, raw_url=GITHUB_SCRIPT_RAW_URL):
    target_url = _normalize_raw_script_url(raw_url)
    req = urllib.request.Request(
        target_url,
        headers={
            "User-Agent": f"Agouti-AppImage-Manager/{current_version} (+{APP_WEBSITE})",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw_bytes = resp.read()
    text = decode_cli_bytes(raw_bytes)
    match = VERSION_RE.search(text)
    if not match:
        return None
    remote_ver = match.group(1).strip()
    if _parse_version_tuple(remote_ver) > _parse_version_tuple(current_version):
        return remote_ver, raw_bytes
    return None


def _parse_shell_like_path_config(cfg_path, keys):
    if not cfg_path or not os.path.isfile(cfg_path):
        return None
    try:
        with open(cfg_path, "r", encoding="utf-8", errors="ignore") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, val = line.split("=", 1)
                    key_clean = k.strip().lower()
                    if key_clean in keys:
                        candidate = val.strip().strip('"').strip("'")
                        expanded = os.path.expanduser(candidate)
                        if expanded.startswith("/"):
                            return expanded
    except OSError:
        pass
    return None


def detect_apps_directory(engine="appman"):
    eng = (engine or "appman").lower()
    if eng == "am":
        configured = _parse_shell_like_path_config(
            AM_CONFIG_FILE,
            {"appsdir", "apps_dir", "amdir", "am_dir", "installdir", "install_dir", "path"},
        )
        if configured:
            return configured
        for cand in ("/opt", "/usr/local/share/applications"):
            if os.path.isdir(cand):
                return cand
        return "/opt"

    configured = _parse_shell_like_path_config(
        APPMAN_CONFIG_FILE,
        {"appsdir", "apps_dir", "appmandir", "appman_dir", "path"},
    )
    if configured:
        return configured
    return os.path.expanduser("~/Applications")


def scan_installed_apps(apps_dir, engine="appman"):
    installed = set()
    if not apps_dir or not os.path.isdir(apps_dir):
        return installed
    eng = (engine or "appman").lower()
    try:
        for entry in os.listdir(apps_dir):
            if entry in IGNORED_INSTALL_DIRS or entry.startswith("."):
                continue
            full_path = os.path.join(apps_dir, entry)
            if not os.path.isdir(full_path):
                continue
            low_name = entry.lower()
            if eng == "am" and apps_dir.rstrip("/") == "/opt":
                has_am_marker = (
                    os.path.isfile(os.path.join(full_path, "remove"))
                    or os.path.isfile(os.path.join(full_path, "AM-updater"))
                    or os.path.isfile(os.path.join(full_path, ".am"))
                    or os.path.isfile(os.path.join(full_path, f"{low_name}.AppImage"))
                )
                if not has_am_marker:
                    continue
            if _is_valid_pkg_name(low_name):
                installed.add(low_name)
    except OSError:
        pass
    return installed


def prune_old_cache_files(max_age_days=CACHE_MAX_AGE_DAYS):
    if max_age_days <= 0:
        return 0
    cutoff = time.time() - (max_age_days * 86400)
    pruned = 0
    for folder in (ICONS_CACHE_DIR, SHOTS_CACHE_DIR):
        if not os.path.isdir(folder):
            continue
        try:
            for fname in os.listdir(folder):
                fpath = os.path.join(folder, fname)
                if not os.path.isfile(fpath):
                    continue
                try:
                    st = os.stat(fpath)
                    if st.st_mtime < cutoff:
                        os.remove(fpath)
                        pruned += 1
                except OSError:
                    pass
        except OSError:
            pass
    return pruned


def fetch_url_text(url, timeout=10):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"Agouti-AppImage-Manager/{APP_VERSION} (+{APP_WEBSITE})"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return decode_cli_bytes(raw)


def fetch_url_bytes(url, timeout=12):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"Agouti-AppImage-Manager/{APP_VERSION}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _is_valid_pkg_name(token):
    if not token:
        return False
    low = token.strip().lower()
    if "." in low and low.split(".")[-1] in {
        "html", "htm", "php", "sh", "py", "js", "css", "json", "xml",
        "png", "jpg", "jpeg", "webp", "avif", "svg", "gif", "tar", "gz", "xz", "zip", "7z"
    }:
        return False
    return bool(PKG_NAME_RE.match(low))


def classify_cli_package_category(name, desc):
    hay = f"{name or ''} {desc or ''}".lower()
    rules = (
        ("Internet", ("browser", "firefox", "chrome", "chromium", "brave", "zen", "tor", "curl", "wget", "ftp", "ssh", "vpn", "mail", "email", "thunderbird", "rss", "download", "torrent", "network", "web")),
        ("Audio", ("audio", "music", "mp3", "flac", "podcast", "sound", "synth", "player", "spotify", "audacity", "radio")),
        ("Video", ("video", "movie", "media", "vlc", "mpv", "obs", "ffmpeg", "stream", "yt-dlp", "youtube", "subtitle", "codec")),
        ("Graphics", ("image", "photo", "paint", "draw", "gimp", "inkscape", "krita", "blender", "svg", "icon", "color", "camera", "viewer", "screenshot")),
        ("Office", ("office", "document", "pdf", "writer", "calc", "sheet", "spreadsheet", "note", "markdown", "latex", "ebook", "reader", "calendar")),
        ("Games", ("game", "emulator", "steam", "retro", "play", "rpg", "puzzle", "minecraft", "wine", "lutris", "dosbox")),
        ("Development", ("code", "editor", "ide", "git", "github", "python", "rust", "node", "compiler", "debugger", "docker", "api", "json", "sql", "terminal", "vim", "neovim")),
        ("System", ("kernel", "driver", "systemd", "monitor", "disk", "partition", "gparted", "clonezilla", "backup", "vm", "virtualbox", "qemu", "container", "boot", "iso")),
        ("Utilities", ("archive", "zip", "7z", "tar", "clipboard", "search", "calculator", "password", "encrypt", "veracrypt", "file manager", "tool", "utility")),
    )
    for cat, keywords in rules:
        if any(kw in hay for kw in keywords):
            return cat
    return "Uncategorized"


def parse_cli_list_line(raw_line, apps, last_name):
    clean = ANSI_RE.sub("", raw_line)
    stripped = clean.strip()
    if not stripped or stripped == ":":
        return last_name

    low = stripped.lower()
    if (
        low.startswith("you have installed ")
        or low.startswith("list of the ")
        or "list all installable programs" in low
        or "--all" in low
        or "tput: no value for $term" in low
    ):
        return None

    if not stripped.startswith("◆"):
        if last_name in apps:
            extra = stripped
            if extra and extra not in apps[last_name]["desc"]:
                apps[last_name]["desc"] = f"{apps[last_name]['desc']} {extra}".strip()
                apps[last_name]["cat"] = classify_cli_package_category(last_name, apps[last_name]["desc"])
                apps[last_name]["cats"] = [apps[last_name]["cat"]]
        return last_name

    body = stripped.lstrip("◆").strip()
    if " : " in body:
        raw_name, raw_desc = body.split(" : ", 1)
    elif ":" in body:
        raw_name, raw_desc = body.split(":", 1)
    else:
        raw_name, raw_desc = body, ""

    name_part = raw_name.strip()
    if not name_part or any(ch.isspace() for ch in name_part):
        return None

    name = name_part.lower()
    if not _is_valid_pkg_name(name):
        return None

    desc = raw_desc.strip() or f"Portable AppImage package '{name}'."
    cat = classify_cli_package_category(name, desc)
    apps[name] = {
        "name": name,
        "ver": "",
        "cat": cat,
        "cats": [cat],
        "desc": desc,
        "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
        "shot_url": None,
    }
    return name


def _emoji_for_category(cat_name):
    c = (cat_name or "").strip().lower()
    if not c or c == "all":
        return "🐾"
    if c == "uncategorized":
        return "📁"
    mapping = (
        (("ai",), "🤖"),
        (("android",), "📱"),
        (("appimage", "portable", "metapackage"), "📦"),
        (("audio",), "🎵"),
        (("comic", "graphic"), "🎨"),
        (("command line", "development"), "🖥️"),
        (("communication",), "💬"),
        (("disk", "file manager", "system monitor", "system"), "💽"),
        (("education",), "🎓"),
        (("emulator", "game", "steam"), "🎮"),
        (("finance", "wallet"), "💰"),
        (("gnome", "kde", "virtual machine", "wine"), "🪟"),
        (("internet", "web app", "web browser", "youtube"), "🌐"),
        (("office",), "🗂️"),
        (("password",), "🔐"),
        (("video",), "🎬"),
        (("utilities",), "🧰"),
    )
    for keywords, emoji in mapping:
        if any(kw in c for kw in keywords):
            return emoji
    return "📂"


def _icon_candidates_for_category(cat_name):
    c = (cat_name or "").strip().lower()
    if not c or c == "all":
        return ["view-grid-symbolic", "applications-other", "folder"]
    if c == "uncategorized":
        return ["folder", "inode-directory"]
    mapping = (
        (("ai",), ["applications-science", "system-run", "folder"]),
        (("android",), ["phone", "smartphone", "applications-other", "folder"]),
        (("appimage", "portable", "metapackage"), ["package-x-generic", "applications-other", "folder"]),
        (("audio",), ["applications-multimedia", "audio-x-generic", "folder"]),
        (("comic", "graphic"), ["applications-graphics", "image-x-generic", "folder"]),
        (("command line", "development"), ["utilities-terminal", "terminal", "folder"]),
        (("communication",), ["mail-message-new", "internet-mail", "user-available", "folder"]),
        (("disk", "file manager", "system monitor", "system"), ["drive-harddisk", "system-file-manager", "utilities-system-monitor", "folder"]),
        (("education",), ["applications-education", "accessories-dictionary", "folder"]),
        (("emulator", "game", "steam"), ["applications-games", "input-gaming", "folder"]),
        (("finance", "wallet"), ["accessories-calculator", "applications-office", "folder"]),
        (("gnome", "kde", "virtual machine", "wine"), ["computer", "applications-system", "folder"]),
        (("internet", "web app", "web browser", "youtube"), ["applications-internet", "web-browser", "folder"]),
        (("office",), ["applications-office", "x-office-document", "folder"]),
        (("password",), ["dialog-password", "security-high", "preferences-system-privacy", "folder"]),
        (("video",), ["video-x-generic", "applications-multimedia", "folder"]),
        (("utilities",), ["applications-utilities", "preferences-system", "folder"]),
    )
    for keywords, candidates in mapping:
        if any(kw in c for kw in keywords):
            return candidates
    return ["folder", "inode-directory"]


def format_category_label(cat_name, show_icons=True):
    clean_name = (cat_name or "Uncategorized").strip() or "Uncategorized"
    if not show_icons:
        return clean_name
    emoji = _emoji_for_category(clean_name)
    return f"{emoji}  {clean_name}"


def _normalize_category_label(raw_label, slug=""):
    cleaned = re.sub(r"\s+", " ", html.unescape(str(raw_label or ""))).strip()
    cleaned = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", cleaned).strip()
    s = (slug or "").strip().lower()

    canonical_by_slug = {
        "ai": "AI",
        "android": "Android",
        "appimage-on-the-fly": "Appimage ON The Fly",
        "appimages": "Appimages",
        "audio": "Audio",
        "comic": "Comic",
        "command-line": "Command Line",
        "communication": "Communication",
        "disk": "Disk",
        "education": "Education",
        "emulator": "Emulator",
        "emulators": "Emulator",
        "file-manager": "File Manager",
        "file-managers": "File Manager",
        "finance": "Finance",
        "game": "Game",
        "games": "Game",
        "gnome": "GNOME",
        "graphic": "Graphic",
        "graphics": "Graphic",
        "internet": "Internet",
        "kde": "KDE",
        "metapackages": "Metapackages",
        "office": "Office",
        "password": "Password",
        "system-monitor": "System Monitor",
        "video": "Video",
        "web-app": "Web App",
        "web-browser": "Web Browser",
        "youtube": "YouTube",
    }
    if s in canonical_by_slug:
        return canonical_by_slug[s]

    low = cleaned.lower()
    singular_map = {
        "emulators": "Emulator",
        "file managers": "File Manager",
        "games": "Game",
        "graphics": "Graphic",
        "web apps": "Web App",
        "web browsers": "Web Browser",
        "command-line": "Command Line",
    }
    if low in singular_map:
        return singular_map[low]

    if not cleaned or len(cleaned) > 40:
        return s.replace("-", " ").title() if s else "Uncategorized"
    return cleaned


def _clean_catalog_text(value):
    if value is None:
        return ""
    txt = html.unescape(str(value))
    txt = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r"\.{2,}$", ".", txt)
    return txt


def _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members=None, desc=None):
    if cat_members is not None:
        bucket = cat_members.setdefault(key, [])
        if cat_label not in bucket:
            bucket.append(cat_label)
    if key not in slug_to_cat:
        slug_to_cat[key] = cat_label
    if key not in web_apps:
        web_apps[key] = {
            "name": key,
            "ver": "",
            "cat": cat_label,
            "cats": [cat_label],
            "desc": desc or f"AppImage listed under {cat_label} on portable-linux-apps.github.io.",
            "icon_url": f"{BASE_WEB_URL}/icons/{key}.webp",
            "shot_url": None,
        }
    else:
        cats_list = web_apps[key].setdefault("cats", [])
        if cat_label not in cats_list:
            cats_list.append(cat_label)
        if desc and (
            not web_apps[key].get("desc")
            or web_apps[key]["desc"].startswith("AppImage listed under ")
        ):
            web_apps[key]["desc"] = desc


def _parse_json_items_into_catalog(payload, cat_label, slug_to_cat, web_apps, cat_members=None):
    if isinstance(payload, dict):
        for wrapper in ("apps", "packages", "items", "data", "programs"):
            if wrapper in payload and isinstance(payload[wrapper], (dict, list)):
                payload = payload[wrapper]
                break

    count = 0
    if isinstance(payload, dict):
        for pkg_slug, meta in payload.items():
            key = _clean_catalog_text(pkg_slug).lower()
            if not _is_valid_pkg_name(key):
                continue
            if isinstance(meta, dict):
                desc = _clean_catalog_text(meta.get("description") or meta.get("desc") or meta.get("summary") or "")
            else:
                desc = _clean_catalog_text(meta)
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc or None)
            count += 1
    elif isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict):
                raw_name = item.get("name") or item.get("slug") or item.get("pkg") or item.get("id") or ""
                key = _clean_catalog_text(raw_name).lower()
                desc = _clean_catalog_text(item.get("description") or item.get("desc") or item.get("summary") or "")
            else:
                key = _clean_catalog_text(item).lower()
                desc = ""
            if not _is_valid_pkg_name(key):
                continue
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc or None)
            count += 1
    return count


def _parse_html_apps_into_catalog(cat_html, cat_label, slug_to_cat, web_apps, cat_members=None):
    seen_in_page = set()
    count = 0

    anchor_re = re.compile(r'<a\b[^>]*href=["\x27]([^"\x27#?]+)["\x27][^>]*>(.*?)</a>', re.I | re.S)
    for href, inner_html in anchor_re.findall(cat_html):
        clean_href = html.unescape(href.strip())
        m = re.search(r"(?:^|[/:\\#?]|(?:\.\./)+)app/([a-z0-9._+-]+?)(?:\.html)?$", clean_href, re.I)
        if not m:
            continue
        key = _clean_catalog_text(m.group(1)).lower()
        if not _is_valid_pkg_name(key):
            continue
        plain_text = _clean_catalog_text(re.sub(r"<[^>]+>", " ", inner_html))
        desc = None
        if plain_text and plain_text.lower() != key:
            if len(plain_text) <= 240 and not plain_text.lower().startswith("categories"):
                desc = plain_text
        _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc)
        if key not in seen_in_page:
            seen_in_page.add(key)
            count += 1

    for app_slug in re.findall(
        r'''(?:^|["\x27=:/\?#\s]|(?:\.\./)+)app/([a-z0-9._+-]+)(?:\.html)?(?=["\x27?#&\s/<]|$)''',
        cat_html,
        re.I,
    ):
        key = _clean_catalog_text(app_slug).lower()
        if not _is_valid_pkg_name(key):
            continue
        _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members)
        if key not in seen_in_page:
            seen_in_page.add(key)
            count += 1

    for attr_val in re.findall(
        r'\bdata-(?:app|pkg|package|slug)=["\x27]([^"\x27]+)["\x27]',
        cat_html,
        re.I,
    ):
        key = _clean_catalog_text(attr_val).lower()
        if _is_valid_pkg_name(key):
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members)
            if key not in seen_in_page:
                seen_in_page.add(key)
                count += 1

    return count


def _collect_category_links_from_html(html_text, page_url, skip_slugs, seen_urls, seen_slugs, cat_entries):
    link_re = re.compile(r'<a\b[^>]*href=["\x27]([^"\x27#?]+)["\x27][^>]*>(.*?)</a>', re.I | re.S)
    for href, title_txt in link_re.findall(html_text):
        raw_href = html.unescape(href.strip())
        if not raw_href or raw_href.startswith("#") or raw_href.lower().startswith(("mailto:", "javascript:")):
            continue
        full_url = urllib.parse.urljoin(page_url, raw_href)
        parsed = urllib.parse.urlparse(full_url)
        if parsed.netloc and "portable-linux-apps.github.io" not in parsed.netloc:
            continue
        clean_path = parsed.path.rstrip("/")
        if "/app/" in clean_path or not clean_path or clean_path == "/":
            continue
        if not re.search(r"/(?:en/)?(?:categories/)?[a-z0-9._-]+\.(?:html|json)$", clean_path, re.I):
            continue

        slug = os.path.splitext(os.path.basename(clean_path))[0].lower()
        if not slug or slug in skip_slugs or slug in seen_slugs:
            continue
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        seen_slugs.add(slug)

        raw_label = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", title_txt))).strip()
        cat_label = _normalize_category_label(raw_label, slug=slug)
        cat_entries.append((full_url, cat_label, slug))


def discover_site_categories_and_apps(status_cb=None, log_cb=None):
    skip_slugs = {
        "apps", "new", "faq", "wiki", "index", "recent", "search",
        "about", "contact", "contribute", "donate", "en", "categories", "all",
    }
    ordered_cats = []
    slug_to_cat = {}
    web_apps = {}
    cat_members = {}

    if status_cb:
        status_cb("Fetching categories from portable-linux-apps.github.io...")

    index_html = fetch_url_text(APPS_INDEX_URL, timeout=12)

    seen_urls = set()
    seen_slugs = set()
    cat_entries = []
    _collect_category_links_from_html(
        index_html, APPS_INDEX_URL, skip_slugs, seen_urls, seen_slugs, cat_entries
    )

    idx = 0
    while idx < len(cat_entries):
        cat_url, cat_label, slug = cat_entries[idx]
        idx += 1
        total_cats = len(cat_entries)

        if cat_label not in ordered_cats:
            ordered_cats.append(cat_label)
        if status_cb:
            status_cb(f"Scanning category {idx}/{total_cats}: {cat_label}...")

        loaded_count = 0
        for json_url in (
            f"{BASE_WEB_URL}/categories/{slug}.json",
            f"{BASE_WEB_URL}/en/categories/{slug}.json",
            f"{BASE_WEB_URL}/{slug}.json",
        ):
            try:
                raw_json = fetch_url_text(json_url, timeout=10)
                payload = json.loads(raw_json)
                added = _parse_json_items_into_catalog(
                    payload, cat_label, slug_to_cat, web_apps, cat_members
                )
                if added > 0:
                    loaded_count = added
                    break
            except Exception:
                continue

        for html_url in (
            cat_url,
            f"{BASE_WEB_URL}/en/{slug}.html",
            f"{BASE_WEB_URL}/{slug}.html",
        ):
            try:
                cat_html = fetch_url_text(html_url, timeout=10)
                _collect_category_links_from_html(
                    cat_html, html_url, skip_slugs, seen_urls, seen_slugs, cat_entries
                )
                added = _parse_html_apps_into_catalog(
                    cat_html, cat_label, slug_to_cat, web_apps, cat_members
                )
                if added > 0:
                    loaded_count = max(loaded_count, added)
                    break
            except Exception as exc:
                if log_cb and loaded_count == 0:
                    log_cb(f"  [category page note ({cat_label} @ {html_url}): {exc}]")

        if log_cb:
            member_total = sum(1 for k, v in cat_members.items() if cat_label in v)
            if loaded_count == 0:
                log_cb(f"  [warning: 0 items parsed for category '{cat_label}' (slug={slug})]")
            else:
                log_cb(f"  [category '{cat_label}': parsed {loaded_count} ref(s), {member_total} unique app(s)]")

    return ordered_cats, slug_to_cat, web_apps


def extract_media_urls_from_app_page(app_name):
    slug = urllib.parse.quote(app_name.strip().lower())
    page_url = APP_PAGE_TEMPLATE.format(name=slug)
    page_html = fetch_url_text(page_url, timeout=10)

    icon_url = None
    shot_url = None

    for raw_url in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', page_html, re.I):
        full = urllib.parse.urljoin(page_url, html.unescape(raw_url.strip()))
        low = full.lower()
        if not any(ext in low for ext in (".avif", ".webp", ".png", ".jpg", ".jpeg")):
            continue
        if "no-icon" in low or "contribute_ss" in low:
            continue
        if ("/icons/" in low or f"/{slug}" in low) and not icon_url:
            icon_url = full
        if ("pla-shots" in low or "/shots/" in low or "screenshot" in low or "shot" in low) and not shot_url:
            shot_url = full

    if not icon_url:
        icon_url = f"{BASE_WEB_URL}/icons/{slug}.webp"

    return icon_url, shot_url


def _decode_pixbuf_with_fallbacks(file_path):
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(file_path)
        if pb:
            return pb
    except Exception:
        pass

    try:
        from PIL import Image
        with Image.open(file_path) as im:
            im = im.convert("RGBA")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(buf.getvalue())
            loader.close()
            pb = loader.get_pixbuf()
            if pb:
                return pb
    except Exception:
        pass

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name

    try:
        converters = []
        if shutil.which("ffmpeg"):
            converters.append(["ffmpeg", "-y", "-loglevel", "error", "-i", file_path, tmp_png])
        if shutil.which("magick"):
            converters.append(["magick", file_path, tmp_png])
        if shutil.which("convert"):
            converters.append(["convert", file_path, tmp_png])

        for cmd in converters:
            try:
                res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                if res.returncode == 0 and os.path.isfile(tmp_png) and os.path.getsize(tmp_png) > 0:
                    pb = GdkPixbuf.Pixbuf.new_from_file(tmp_png)
                    if pb:
                        return pb
            except Exception:
                pass
    finally:
        if os.path.isfile(tmp_png):
            try:
                os.remove(tmp_png)
            except OSError:
                pass

    return None


def _looks_like_real_prompt(lines):
    if not lines:
        return False
    non_warn = [
        ln for ln in lines
        if not ln.lower().startswith("warning:")
        and "is not in path" not in ln.lower()
        and not set(ln) <= {"=", "-", "*"}
    ]
    if not non_warn:
        return False
    tail = non_warn[-1]
    if PROMPT_CUE_RE.search(tail):
        return True
    for ln in non_warn[-4:]:
        if re.search(r"^\s*\d+\.\s+.+", ln) and any(
            k in " ".join(non_warn[-6:]).lower() for k in ("install", "select", "choose", "option", "local", "system", "language")
        ):
            return True
    return False


def _terminate_proc_group(proc):
    if not proc or proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:
        try:
            proc.terminate()
        except Exception:
            pass


def themed_icon_button(icon_names, tooltip_text, toggle=False):
    btn = Gtk.ToggleButton() if toggle else Gtk.Button()
    btn.set_relief(Gtk.ReliefStyle.NONE)
    chosen = resolve_icon_name(icon_names)
    img = (
        Gtk.Image.new_from_icon_name(chosen, TOOLBAR_ICON_SIZE)
        if chosen
        else Gtk.Image.new_from_icon_name("system-run", TOOLBAR_ICON_SIZE)
    )
    btn.set_image(img)
    btn.set_always_show_image(True)
    btn.set_tooltip_text(tooltip_text)
    return btn


def _make_action_button(label_text, emoji_prefix, icon_candidates):
    btn = Gtk.Button()
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    row.set_halign(Gtk.Align.CENTER)

    icon_name = resolve_icon_name(icon_candidates)
    if icon_name:
        img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.BUTTON)
        row.pack_start(img, False, False, 0)
    elif emoji_prefix:
        emo = Gtk.Label(label=emoji_prefix)
        row.pack_start(emo, False, False, 0)

    lbl = Gtk.Label(label=label_text)
    row.pack_start(lbl, False, False, 0)
    btn.add(row)
    return btn


class AgoutiGtkWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=APP_SHORT_NAME)
        self.set_default_size(1060, 640)
        self.connect("destroy", self._on_destroy)
        self.connect("key-press-event", self._on_key_press)

        os.makedirs(ICONS_CACHE_DIR, exist_ok=True)
        os.makedirs(SHOTS_CACHE_DIR, exist_ok=True)
        prune_old_cache_files(CACHE_MAX_AGE_DAYS)

        icon_theme = Gtk.IconTheme.get_default()
        if icon_theme:
            icon_theme.append_search_path(os.path.expanduser("~/.local/share/icons"))

        self._embedded_icon_pixbuf = load_embedded_icon(ICON_B64)
        if self._embedded_icon_pixbuf:
            self.set_icon(self._embedded_icon_pixbuf)
            Gtk.Window.set_default_icon_list([self._embedded_icon_pixbuf])
        else:
            app_icon = resolve_icon_name(APP_WINDOW_ICON_CANDIDATES)
            if app_icon:
                Gtk.Window.set_default_icon_name(app_icon)
                self.set_icon_name(app_icon)

        _local_bin = os.path.expanduser("~/.local/bin")
        _path_parts = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
        if _local_bin not in _path_parts:
            _path_parts.insert(0, _local_bin)
            os.environ["PATH"] = os.pathsep.join(_path_parts)

        has_appman = bool(shutil.which("appman"))
        has_am = bool(shutil.which("am"))
        self._first_run_missing_engine = (not has_appman and not has_am)
        if has_appman or self._first_run_missing_engine:
            default_cli = "appman"
        else:
            default_cli = "am"

        self.cli_cmd = default_cli
        self.show_category_icons = True
        self.catalog_source = "web_only"

        self.web_apps = []
        self.web_category_order = []
        self.cli_apps = []
        self.cli_category_order = []

        self.apps_dir = detect_apps_directory(self.cli_cmd)
        self.apps = []
        self.current_cat = "All"
        self.busy = False
        self.selected_name = None
        self._current_shot_path = None
        self._updating_list = False
        self._initial_split_set = False
        self._pulse_source_id = None

        self._pending_script_version = None
        self._pending_script_bytes = None

        self._active_proc = None
        self._active_pty_master_fd = None
        self._waiting_for_input = False

        self._base_css = Gtk.CssProvider()
        self._base_css.load_from_data(BORDERLESS_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self._base_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._state_css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self._state_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._build_ui()
        self._load_cached_or_initial_data()
        self.connect("configure-event", self._on_first_configure)

    def _close_active_pty(self):
        fd = self._active_pty_master_fd
        self._active_pty_master_fd = None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def _on_destroy(self, _win):
        _terminate_proc_group(self._active_proc)
        self._close_active_pty()
        Gtk.main_quit()

    def _reset_panes(self):
        alloc = self.get_allocation()
        width = alloc.width if alloc.width > 100 else 1060
        cat_w = 205
        desc_w = max(380, int(width * 0.37))
        pkg_w = max(260, width - cat_w - desc_w - 32)
        self.left_paned.set_position(cat_w)
        self.pkg_desc_paned.set_position(pkg_w)

    def _start_progress_pulse(self):
        self._stop_progress_pulse()
        self.progress.set_pulse_step(0.12)
        self.progress.pulse()

        def _tick():
            if not self.busy:
                self._pulse_source_id = None
                return False
            self.progress.pulse()
            return True

        self._pulse_source_id = GLib.timeout_add(120, _tick)

    def _stop_progress_pulse(self, final_fraction=0.0):
        if self._pulse_source_id is not None:
            GLib.source_remove(self._pulse_source_id)
            self._pulse_source_id = None
        self.progress.set_fraction(final_fraction)

    def _on_first_configure(self, _win, event):
        if not self._initial_split_set and event.width > 100:
            self._initial_split_set = True
            self._reset_panes()

    def _on_key_press(self, _win, event):
        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        if mods != Gdk.ModifierType.CONTROL_MASK:
            return False

        keyval = Gdk.keyval_to_lower(event.keyval)
        if keyval == Gdk.KEY_q:
            self._on_destroy(self)
            return True
        if keyval == Gdk.KEY_f:
            self.ent_search.grab_focus()
            return True
        if keyval == Gdk.KEY_r:
            if not self.busy:
                self._on_refresh(self.btn_refresh)
            return True
        if keyval == Gdk.KEY_u:
            if not self.busy:
                self._on_upgrade(self.btn_upgrade)
            return True
        if keyval == Gdk.KEY_i:
            if not self.busy:
                self.btn_installed.set_active(not self.btn_installed.get_active())
            return True
        if keyval == Gdk.KEY_z:
            if not self.busy:
                self._on_undo(self.btn_undo)
            return True
        if keyval == Gdk.KEY_t:
            self.btn_term.set_active(not self.btn_term.get_active())
            return True
        if keyval == Gdk.KEY_y:
            if not self.busy:
                self._on_apply(self.btn_apply)
            return True
        return False

    def _build_ui(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        root.set_border_width(8)
        self.add(root)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        root.pack_start(top, False, False, 0)

        self.btn_refresh = themed_icon_button(["view-refresh", "reload"], "Refresh catalog (Ctrl+R)")
        self.btn_refresh.connect("clicked", self._on_refresh)
        top.pack_start(self.btn_refresh, False, False, 0)

        self.btn_upgrade = themed_icon_button(
            UPGRADE_BUTTON_ICON_CANDIDATES,
            "Upgrade installed AppImages (Ctrl+U)"
        )
        self.btn_upgrade.connect("clicked", self._on_upgrade)
        top.pack_start(self.btn_upgrade, False, False, 0)

        self.btn_installed = themed_icon_button(
            INSTALLED_TOGGLE_ICON_CANDIDATES,
            "Show installed only (Ctrl+I)",
            toggle=True
        )
        self.btn_installed.connect("toggled", lambda *_: self._refresh_list())
        top.pack_start(self.btn_installed, False, False, 0)

        self.btn_term = themed_icon_button(
            ["utilities-terminal", "terminal"],
            "Toggle terminal output (Ctrl+T)",
            toggle=True
        )
        self._term_sig = self.btn_term.connect("toggled", self._on_term_toggled)
        top.pack_start(self.btn_term, False, False, 0)

        self.btn_undo = themed_icon_button(UNDO_BUTTON_ICON_CANDIDATES, "Undo pending selections (Ctrl+Z)")
        self.btn_undo.connect("clicked", self._on_undo)
        top.pack_start(self.btn_undo, False, False, 0)

        self.btn_apply = themed_icon_button(["emblem-ok", "gtk-apply"], "Apply staged changes (Ctrl+Y)")
        self.btn_apply.connect("clicked", self._on_apply)
        top.pack_start(self.btn_apply, False, False, 0)

        self.ent_search = Gtk.SearchEntry()
        self.ent_search.set_placeholder_text("Search name or description")
        self.ent_search.set_tooltip_text("Search all packages (Ctrl+F)")
        self.ent_search.set_width_chars(24)
        self.ent_search.connect("search-changed", lambda *_: self._refresh_list())
        top.pack_start(self.ent_search, False, False, 4)

        self.btn_about = themed_icon_button(ABOUT_ICON_CANDIDATES, "About Agouti AppImage Manager")
        self.btn_about.connect("clicked", self._on_show_about)
        top.pack_end(self.btn_about, False, False, 0)

        self.btn_settings = themed_icon_button(SETTINGS_ICON_CANDIDATES, "Settings")
        self.btn_settings.connect("clicked", self._on_open_settings)
        top.pack_end(self.btn_settings, False, False, 0)

        self.btn_self_update = Gtk.Button()
        self.btn_self_update.set_relief(Gtk.ReliefStyle.NONE)
        if self._embedded_icon_pixbuf:
            upd_pb = self._embedded_icon_pixbuf.scale_simple(24, 24, GdkPixbuf.InterpType.BILINEAR)
            self.btn_self_update.set_image(Gtk.Image.new_from_pixbuf(upd_pb))
        else:
            self.btn_self_update.set_image(Gtk.Image.new_from_icon_name("system-software-update", TOOLBAR_ICON_SIZE))
        self.btn_self_update.set_always_show_image(True)
        self.btn_self_update.set_no_show_all(True)
        self.btn_self_update.hide()
        self.btn_self_update.connect("clicked", self._on_self_update_clicked)
        top.pack_end(self.btn_self_update, False, False, 0)

        self.left_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        root.pack_start(self.left_paned, True, True, 0)

        cat_frame = Gtk.Frame(label="Categories")
        cat_frame.set_size_request(145, -1)
        cat_sw = Gtk.ScrolledWindow()
        cat_sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.cat_list = Gtk.ListBox()
        self.cat_list.connect("row-selected", self._on_cat_selected)
        cat_sw.add(self.cat_list)
        cat_frame.add(cat_sw)
        self.left_paned.pack1(cat_frame, resize=False, shrink=False)

        self.pkg_desc_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.left_paned.pack2(self.pkg_desc_paned, resize=True, shrink=False)

        pkg_frame = Gtk.Frame(label="Packages")
        pkg_frame.set_size_request(220, -1)
        pkg_sw = Gtk.ScrolledWindow()
        pkg_sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)

        self.store = Gtk.ListStore(bool, str)
        self.tree = Gtk.TreeView(model=self.store)

        toggle_renderer = Gtk.CellRendererToggle()
        toggle_renderer.connect("toggled", self._on_toggle_cell)
        col_chk = Gtk.TreeViewColumn("✓", toggle_renderer, active=0)
        col_chk.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
        col_chk.set_fixed_width(40)
        self.tree.append_column(col_chk)

        col_pkg = Gtk.TreeViewColumn("Package", Gtk.CellRendererText(), text=1)
        col_pkg.set_expand(True)
        self.tree.append_column(col_pkg)

        self.tree.get_selection().connect("changed", self._on_pkg_selected)
        pkg_sw.add(self.tree)
        pkg_frame.add(pkg_sw)
        self.pkg_desc_paned.pack1(pkg_frame, resize=True, shrink=False)

        desc_frame = Gtk.Frame(label="Description")
        desc_frame.set_size_request(300, -1)
        desc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        desc_box.set_border_width(10)
        desc_frame.add(desc_box)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.img_app = Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        header.pack_start(self.img_app, False, False, 0)

        meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.lbl_title = Gtk.Label(label="Select a package", xalign=0)
        self.lbl_title.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_title.set_max_width_chars(28)
        self.lbl_title.get_style_context().add_class("title-4")
        self.lbl_cat = Gtk.Label(label="", xalign=0)
        self.lbl_cat.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_cat.set_opacity(0.7)
        meta.pack_start(self.lbl_title, False, False, 0)
        meta.pack_start(self.lbl_cat, False, False, 0)
        header.pack_start(meta, True, True, 0)
        desc_box.pack_start(header, False, False, 0)

        desc_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        self.txt_desc = Gtk.TextView()
        self.txt_desc.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.txt_desc.set_editable(False)
        self.txt_desc.set_cursor_visible(False)
        desc_sw = Gtk.ScrolledWindow()
        desc_sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        desc_sw.add(self.txt_desc)
        desc_box.pack_start(desc_sw, True, True, 0)

        self.shot_event_box = Gtk.EventBox()
        self.shot_event_box.set_above_child(True)
        self.shot_event_box.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.shot_event_box.set_tooltip_text("Click screenshot to enlarge")
        self.shot_event_box.connect("button-press-event", self._on_shot_clicked)
        self.img_shot = Gtk.Image()
        self.img_shot.set_halign(Gtk.Align.CENTER)
        self.shot_event_box.add(self.img_shot)
        self.shot_event_box.set_no_show_all(True)
        self.shot_event_box.hide()
        desc_box.pack_end(self.shot_event_box, False, False, 4)

        self.pkg_desc_paned.pack2(desc_frame, resize=False, shrink=False)

        self.revealer = Gtk.Revealer()
        self.revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.revealer.set_reveal_child(False)

        term_frame = Gtk.Frame(label="Terminal Output")
        term_outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        term_outer.set_border_width(6)
        term_sw = Gtk.ScrolledWindow()
        term_sw.set_size_request(-1, 145)
        self.txt_term = Gtk.TextView()
        self.txt_term.set_editable(False)
        self.txt_term.set_monospace(True)
        self.term_buf = self.txt_term.get_buffer()
        term_sw.add(self.txt_term)
        term_outer.pack_start(term_sw, True, True, 0)

        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.ent_term_input = Gtk.Entry()
        self.ent_term_input.set_placeholder_text("Type input for running command and press Enter...")
        self.ent_term_input.connect("activate", self._on_terminal_input_activate)
        self.btn_term_send = Gtk.Button(label="Send")
        self.btn_term_send.set_relief(Gtk.ReliefStyle.NONE)
        self.btn_term_send.connect("clicked", self._on_terminal_input_activate)
        self.btn_term_stop = Gtk.Button(label="Stop")
        self.btn_term_stop.set_relief(Gtk.ReliefStyle.NONE)
        self.btn_term_stop.connect("clicked", self._on_stop_active_process)
        input_row.pack_start(self.ent_term_input, True, True, 0)
        input_row.pack_start(self.btn_term_send, False, False, 0)
        input_row.pack_start(self.btn_term_stop, False, False, 0)
        term_outer.pack_start(input_row, False, False, 0)

        term_frame.add(term_outer)
        self.revealer.add(term_frame)
        root.pack_start(self.revealer, False, False, 0)

        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_status = Gtk.Label(label="Ready.", xalign=0)
        self.progress = Gtk.ProgressBar()
        self.progress.set_size_request(240, -1)
        bottom.pack_start(self.lbl_status, True, True, 0)
        bottom.pack_end(self.progress, False, False, 0)
        root.pack_start(bottom, False, False, 0)

        self._apply_busy_css()

    def _on_self_update_clicked(self, _btn):
        if self.busy or not self._pending_script_bytes:
            return
        script_path = os.path.realpath(__file__)
        remote_ver = self._pending_script_version or "latest"
        self._set_busy(True)
        self._start_progress_pulse()
        self.lbl_status.set_text(f"Updating Agouti AppImage Manager to v{remote_ver}...")
        self._log(f"[update] Writing v{remote_ver} to {script_path}...")

        tmp_path = None
        bak_path = f"{script_path}.bak"
        try:
            parent_dir = os.path.dirname(script_path)
            with tempfile.NamedTemporaryFile(
                prefix=".agm_update_", suffix=".py", dir=parent_dir, delete=False
            ) as tmp:
                tmp_path = tmp.name
                tmp.write(self._pending_script_bytes)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.chmod(tmp_path, 0o755)
            try:
                shutil.copy2(script_path, bak_path)
            except OSError:
                pass
            os.replace(tmp_path, script_path)
            tmp_path = None
        except Exception as exc:
            if tmp_path and os.path.isfile(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            self._set_busy(False)
            self._stop_progress_pulse(0.0)
            self._log(f"[update error: {exc}]")
            self.lbl_status.set_text(f"Self-update failed: {exc}")
            return

        _terminate_proc_group(self._active_proc)
        self._close_active_pty()
        os.execv(sys.executable, [sys.executable, script_path] + sys.argv[1:])

    def _send_input_to_active_proc(self, reply):
        payload = (reply + "\n").encode("utf-8")
        master_fd = self._active_pty_master_fd
        proc = self._active_proc
        if master_fd is not None:
            os.write(master_fd, payload)
            return True
        if proc and proc.poll() is None and proc.stdin:
            proc.stdin.write(payload)
            proc.stdin.flush()
            return True
        return False

    def _on_terminal_input_activate(self, _widget):
        reply = self.ent_term_input.get_text()
        self.ent_term_input.set_text("")
        proc = self._active_proc
        if proc and proc.poll() is None:
            try:
                if self._send_input_to_active_proc(reply):
                    self._log(f"> {reply if reply else '<ENTER>'}")
                    self._waiting_for_input = False
            except Exception as exc:
                self._log(f"[input error: {exc}]")

    def _on_stop_active_process(self, _btn):
        proc = self._active_proc
        if proc and proc.poll() is None:
            _terminate_proc_group(proc)
            self._close_active_pty()
            self._waiting_for_input = False
            self._log("^C (process stopped)")

    def _on_shot_clicked(self, _box, event):
        if getattr(event, "type", None) != Gdk.EventType.BUTTON_PRESS or event.button != 1 or not self._current_shot_path:
            return False
        pixbuf = self._load_pixbuf_scaled(self._current_shot_path, 920, 620)
        if not pixbuf:
            return False

        dlg = Gtk.Dialog(
            title=f"Screenshot — {self.selected_name or 'Preview'}",
            transient_for=self,
            modal=True,
            flags=0,
        )
        btn_close = _make_action_button("Close", "❌", ["window-close", "gtk-close"])
        dlg.add_action_widget(btn_close, Gtk.ResponseType.CLOSE)

        box = dlg.get_content_area()
        box.set_border_width(12)
        img = Gtk.Image.new_from_pixbuf(pixbuf)
        box.pack_start(img, True, True, 0)

        dlg.show_all()
        dlg.run()
        dlg.destroy()
        return True

    def _on_show_about(self, _btn):
        dlg = Gtk.Dialog(title=f"About {APP_SHORT_NAME}", transient_for=self, modal=True, flags=0)
        btn_close = _make_action_button("Close", "✓", ["emblem-ok", "window-close"])
        dlg.add_action_widget(btn_close, Gtk.ResponseType.CLOSE)

        area = dlg.get_content_area()
        area.set_border_width(16)
        area.set_spacing(10)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        if self._embedded_icon_pixbuf:
            w, h = self._embedded_icon_pixbuf.get_width(), self._embedded_icon_pixbuf.get_height()
            scale = min(64 / max(1, w), 64 / max(1, h), 1.0)
            logo_pb = self._embedded_icon_pixbuf.scale_simple(
                max(1, int(w * scale)), max(1, int(h * scale)), GdkPixbuf.InterpType.BILINEAR
            )
            header.pack_start(Gtk.Image.new_from_pixbuf(logo_pb), False, False, 0)

        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title_box.set_valign(Gtk.Align.CENTER)
        title_lbl = Gtk.Label(xalign=0)
        title_lbl.set_markup(
            f"<big><b>{html.escape(APP_SHORT_NAME)}</b></big>  "
            f"<span alpha='70%'>v{html.escape(APP_VERSION)}</span>"
        )
        subtitle_lbl = Gtk.Label(
            label="Lightweight Synaptic-style AppImage package manager for AM & AppMan",
            xalign=0,
        )
        subtitle_lbl.set_opacity(0.75)
        title_box.pack_start(title_lbl, False, False, 0)
        title_box.pack_start(subtitle_lbl, False, False, 0)
        header.pack_start(title_box, True, True, 0)
        area.pack_start(header, False, False, 0)

        desc_lbl = Gtk.Label(xalign=0)
        desc_lbl.set_use_markup(True)
        desc_lbl.set_line_wrap(True)
        desc_lbl.set_max_width_chars(58)
        desc_lbl.set_markup(
            "Named after the agouti—the small, nimble cousin of the capybara known for moving "
            "fast, traveling light, and caching seeds across the forest floor—Agouti AppImage "
            "Manager keeps your AppImages organized without getting in your way.\n\n"
            f'Originally built for <a href="{html.escape(APP_WEBSITE)}">Agouti Linux</a> as a '
            "simpler, snappier, single-file alternative to heavier AM GUIs."
        )
        area.pack_start(desc_lbl, False, False, 0)

        area.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        ack_lbl = Gtk.Label(xalign=0)
        ack_lbl.set_use_markup(True)
        ack_lbl.set_line_wrap(True)
        ack_lbl.set_max_width_chars(58)
        ack_lbl.set_markup(
            '<b>Acknowledgements</b>\n'
            'Big thanks to <a href="https://github.com/ivan-hc">Ivan (ivan-hc)</a>, creator of '
            '<a href="https://github.com/ivan-hc/AM">AM</a> and '
            '<a href="https://github.com/ivan-hc/AppMan">AppMan</a>, and to the '
            '<a href="https://portable-linux-apps.github.io">Portable Linux Apps</a> community '
            'for maintaining the AppImage database and ecosystem.'
        )
        area.pack_start(ack_lbl, False, False, 0)

        area.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        links_lbl = Gtk.Label(xalign=0)
        links_lbl.set_use_markup(True)
        links_lbl.set_markup(
            f'Project page: <a href="{html.escape(APP_WEBSITE)}">{html.escape(APP_WEBSITE)}</a>\n'
            f'© 2026 <a href="{html.escape(ADRIAN_BIO_URL)}">{html.escape(APP_AUTHOR)}</a> / '
            f'<a href="{html.escape(PRIMENETWERX_URL)}">PrimeNetwerx</a>  •  '
            f'License: <a href="https://www.gnu.org/licenses/gpl-3.0.html">GNU GPL v3.0</a>'
        )
        area.pack_start(links_lbl, False, False, 0)

        dlg.show_all()
        dlg.run()
        dlg.destroy()

    def _prompt_missing_engine_settings(self):
        if self._first_run_missing_engine:
            self._on_open_settings(None)
        return False

    def _on_open_settings(self, _btn):
        dlg = Gtk.Dialog(title="Settings", transient_for=self, modal=True, flags=0)
        btn_ok = _make_action_button("OK", "✓", ["emblem-ok", "object-select", "gtk-ok"])
        btn_cancel = _make_action_button("Cancel", "❌", ["window-close", "process-stop", "gtk-cancel"])
        dlg.add_action_widget(btn_ok, Gtk.ResponseType.OK)
        dlg.add_action_widget(btn_cancel, Gtk.ResponseType.CANCEL)

        area = dlg.get_content_area()
        area.set_border_width(14)
        area.set_spacing(10)

        eng_hdr = Gtk.Label(xalign=0)
        eng_hdr.set_markup("<b>Engine</b>")
        area.pack_start(eng_hdr, False, False, 0)

        rb_appman = Gtk.RadioButton.new_with_label(None, "appman (User space)")
        rb_am = Gtk.RadioButton.new_with_label_from_widget(rb_appman, "am (System-wide)")
        if self.cli_cmd == "am":
            rb_am.set_active(True)
        else:
            rb_appman.set_active(True)

        lbl_appman_help = Gtk.Label(
            label="Installs AppImages for the current user (typically ~/Applications) without requiring root.",
            xalign=0,
            margin_start=20,
        )
        lbl_appman_help.set_line_wrap(True)
        lbl_appman_help.set_max_width_chars(56)
        lbl_appman_help.set_opacity(0.8)

        lbl_am_help = Gtk.Label(
            label="Installs AppImages system-wide and requires root / sudo privileges.",
            xalign=0,
            margin_start=20,
        )
        lbl_am_help.set_line_wrap(True)
        lbl_am_help.set_max_width_chars(56)
        lbl_am_help.set_opacity(0.8)

        area.pack_start(rb_appman, False, False, 0)
        area.pack_start(lbl_appman_help, False, False, 0)
        area.pack_start(rb_am, False, False, 0)
        area.pack_start(lbl_am_help, False, False, 0)

        btn_install_engine = Gtk.Button(label="Install Selected Engine")
        btn_install_engine.set_halign(Gtk.Align.START)
        area.pack_start(btn_install_engine, False, False, 4)

        area.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        src_hdr = Gtk.Label(xalign=0)
        src_hdr.set_markup("<b>Catalog Source</b>")
        area.pack_start(src_hdr, False, False, 0)

        rb_web_only = Gtk.RadioButton.new_with_label(None, "Website catalog only (Default)")
        rb_cli_only = Gtk.RadioButton.new_with_label_from_widget(
            rb_web_only, "appman / am list (-l only)"
        )
        if self.catalog_source == "cli_only":
            rb_cli_only.set_active(True)
        else:
            rb_web_only.set_active(True)

        area.pack_start(rb_web_only, False, False, 0)
        area.pack_start(rb_cli_only, False, False, 0)

        chk_icons = Gtk.CheckButton(label="Show category icons")
        chk_icons.set_active(self.show_category_icons)
        area.pack_start(chk_icons, False, False, 4)

        def _selected_engine_choice():
            return "am" if rb_am.get_active() else "appman"

        def _on_install_engine_clicked(_b):
            chosen_eng = _selected_engine_choice()
            dlg.response(Gtk.ResponseType.CANCEL)
            self._install_engine(chosen_eng)

        btn_install_engine.connect("clicked", _on_install_engine_clicked)

        dlg.show_all()
        resp = dlg.run()
        chosen_eng = _selected_engine_choice()
        chosen_source = "cli_only" if rb_cli_only.get_active() else "web_only"
        chosen_icons = chk_icons.get_active()
        dlg.destroy()

        if resp == Gtk.ResponseType.OK:
            engine_changed = chosen_eng != self.cli_cmd
            source_changed = chosen_source != self.catalog_source
            icons_changed = chosen_icons != self.show_category_icons

            self.cli_cmd = chosen_eng
            self.catalog_source = chosen_source
            self.show_category_icons = chosen_icons
            self.apps_dir = detect_apps_directory(self.cli_cmd)

            if shutil.which("appman") or shutil.which("am"):
                self._first_run_missing_engine = False
            self._sync_active_catalog_from_cache(rescan_installed=True)
            self._save_cache()

            if source_changed:
                self.lbl_status.set_text(
                    f"Switched to {'appman / am -l' if self.catalog_source == 'cli_only' else 'website'} cache."
                )
            elif engine_changed:
                self.lbl_status.set_text(
                    f"Switched engine to {self.cli_cmd} ({self.apps_dir}). Rescanned installed apps."
                )
            elif icons_changed:
                self.lbl_status.set_text("Updated category icon display setting.")

    def _reveal_terminal_for_input(self):
        self._set_terminal_open(True)
        self.ent_term_input.grab_focus()
        return False

    def _run_interactive_command(self, cmd_args, use_bash_c=False, auto_choice=None, auto_choice_keywords=()):
        env = non_interactive_env()
        master_fd, slave_fd = pty.openpty()

        def _preexec():
            os.setsid()
            try:
                import fcntl, termios
                fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)
            except Exception:
                pass

        argv = ["bash", "-c", cmd_args] if use_bash_c else cmd_args
        proc = subprocess.Popen(
            argv,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            env=env,
            preexec_fn=_preexec,
            close_fds=True,
        )
        os.close(slave_fd)

        self._active_proc = proc
        self._active_pty_master_fd = master_fd
        self._waiting_for_input = False

        is_remove_cmd = (not use_bash_c) and ("-r" in cmd_args)
        last_output_time = time.monotonic()
        last_partial_time = None
        partial_buf = ""
        lines = []
        auto_sent = False
        remove_nudge_sent = False

        def _clean_chunk(text):
            return ANSI_RE.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))

        def _emit_line(line_txt):
            nonlocal last_output_time, last_partial_time
            s = line_txt.strip()
            if not s or "tput: no value for $term" in s.lower():
                return
            last_output_time = time.monotonic()
            last_partial_time = None
            self._waiting_for_input = False
            lines.append(s)
            GLib.idle_add(self._log, f"  {s}")

        while proc.poll() is None:
            now = time.monotonic()
            readable, _, _ = select.select([master_fd], [], [], 0.2)
            if readable:
                try:
                    chunk = os.read(master_fd, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                clean_txt = _clean_chunk(decode_cli_bytes(chunk))
                combined = partial_buf + clean_txt
                parts = combined.split("\n")
                partial_buf = parts.pop() if parts else ""
                for completed in parts:
                    _emit_line(completed)
                if partial_buf.strip():
                    last_partial_time = time.monotonic()
                    last_output_time = time.monotonic()
                continue

            recent_check = list(lines[-8:])
            if partial_buf.strip():
                recent_check.append(partial_buf.strip())
            has_yn_prompt = any("[y/n]" in ln.lower() or "(y/n)" in ln.lower() for ln in recent_check)

            if is_remove_cmd and has_yn_prompt and not remove_nudge_sent and (now - last_output_time) >= 0.4:
                remove_nudge_sent = True
                try:
                    if self._send_input_to_active_proc("y"):
                        self._waiting_for_input = False
                        GLib.idle_add(self._log, "> y (auto-confirmed remove)")
                        last_output_time = time.monotonic()
                        last_partial_time = None
                        partial_buf = ""
                        continue
                except Exception:
                    pass

            if is_remove_cmd and not remove_nudge_sent and not has_yn_prompt and (now - last_output_time) >= 2.2:
                remove_nudge_sent = True
                try:
                    if self._send_input_to_active_proc(""):
                        GLib.idle_add(self._log, "> <ENTER> (auto-nudge for silent remove)")
                        last_output_time = time.monotonic()
                        last_partial_time = None
                        partial_buf = ""
                        continue
                except Exception:
                    pass

            recent = list(lines[-16:])
            if partial_buf.strip():
                recent.append(partial_buf.strip())

            joined_low = " ".join(recent[-10:]).lower()
            if (
                auto_choice is not None
                and not auto_sent
                and auto_choice_keywords
                and any(kw in joined_low for kw in auto_choice_keywords)
                and (now - last_output_time) >= 1.0
            ):
                auto_sent = True
                try:
                    self._send_input_to_active_proc(auto_choice)
                    GLib.idle_add(self._log, f"> {auto_choice} (auto-selected)")
                    last_output_time = time.monotonic()
                    last_partial_time = None
                    partial_buf = ""
                    continue
                except Exception:
                    pass

            partial_waiting = (
                partial_buf.strip() != ""
                and last_partial_time is not None
                and (now - last_partial_time) >= 1.2
            )
            quiet_waiting = (now - last_output_time) >= 3.5 and len(lines) > 0

            if not self._waiting_for_input and (
                partial_waiting
                or ((now - last_output_time) >= 2.0 and _looks_like_real_prompt(recent))
                or quiet_waiting
            ):
                if partial_buf.strip():
                    p_txt = partial_buf.strip()
                    partial_buf = ""
                    last_partial_time = None
                    lines.append(p_txt)
                    GLib.idle_add(self._log, f"  {p_txt}")
                self._waiting_for_input = True
                GLib.idle_add(self._reveal_terminal_for_input)
                last_output_time = time.monotonic()

        drain_deadline = time.monotonic() + 1.0
        while time.monotonic() < drain_deadline:
            readable, _, _ = select.select([master_fd], [], [], 0.05)
            if not readable:
                break
            try:
                chunk = os.read(master_fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            clean_txt = _clean_chunk(decode_cli_bytes(chunk))
            combined = partial_buf + clean_txt
            parts = combined.split("\n")
            partial_buf = parts.pop() if parts else ""
            for completed in parts:
                _emit_line(completed)

        if partial_buf.strip():
            _emit_line(partial_buf)

        try:
            rc = proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _terminate_proc_group(proc)
            try:
                rc = proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                rc = proc.returncode if proc.returncode is not None else 1
        self._close_active_pty()
        self._active_proc = None
        self._waiting_for_input = False
        return rc

    def _install_engine(self, engine_name, silent_background=False):
        eng = "am" if engine_name == "am" else "appman"
        target_choice = "1" if eng == "am" else "2"
        self._log(f"$ curl -s {AM_INSTALLER_URL} | bash  [target: {eng}, option {target_choice}]")

        def run_installer():
            if not silent_background:
                GLib.idle_add(self._set_busy, True)
                GLib.idle_add(self._start_progress_pulse)
            GLib.idle_add(self.lbl_status.set_text, f"Installing {eng} engine...")

            cmd_str = (
                f'curl -fsSL "{AM_INSTALLER_URL}" -o /tmp/AM-INSTALLER && '
                f'chmod +x /tmp/AM-INSTALLER && /tmp/AM-INSTALLER; '
                f'rm -f /tmp/AM-INSTALLER'
            )
            try:
                self._run_interactive_command(
                    cmd_str,
                    use_bash_c=True,
                    auto_choice=target_choice,
                    auto_choice_keywords=("local installation", "system installation"),
                )
            except Exception as exc:
                GLib.idle_add(self._log, f"  [installer error: {exc}]")

            def done():
                self.cli_cmd = eng
                self.apps_dir = detect_apps_directory(self.cli_cmd)
                if shutil.which("appman") or shutil.which("am"):
                    self._first_run_missing_engine = False
                self._rescan_installed_for_current_engine()
                self._save_cache()
                self._refresh_list()
                if not silent_background:
                    self._set_busy(False)
                    self._stop_progress_pulse(1.0)
                    GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)
                self.lbl_status.set_text(f"Engine setup finished ({self.cli_cmd}).")

            GLib.idle_add(done)

        threading.Thread(target=run_installer, daemon=True).start()

    def _rescan_installed_for_current_engine(self):
        self.apps_dir = detect_apps_directory(self.cli_cmd)
        installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)
        for bucket in (self.web_apps, self.cli_apps):
            existing_names = {a["name"] for a in bucket}
            for name in sorted(installed_set):
                if name not in existing_names and _is_valid_pkg_name(name):
                    cat = classify_cli_package_category(name, "") if bucket is self.cli_apps else "Uncategorized"
                    bucket.append({
                        "name": name,
                        "ver": "",
                        "cat": cat,
                        "cats": [cat],
                        "desc": f"Installed via {self.cli_cmd} in {self.apps_dir}.",
                        "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                        "shot_url": None,
                        "installed": True,
                        "checked": True,
                    })
            for a in bucket:
                is_inst = a["name"] in installed_set
                a["installed"] = is_inst
                a["checked"] = is_inst
        self.apps = self.cli_apps if self.catalog_source == "cli_only" else self.web_apps

    def _apply_busy_css(self):
        css = "list, treeview { opacity: 0.55; }" if self.busy else "list, treeview { opacity: 1.0; }"
        self._state_css.load_from_data(css.encode("utf-8"))

    def _serialize_app_list(self, apps_list):
        return [
            {
                "name": a["name"],
                "ver": a.get("ver", ""),
                "cat": a.get("cat", "Uncategorized"),
                "cats": list(a.get("cats") or [a.get("cat", "Uncategorized")]),
                "desc": a.get("desc", ""),
                "icon_url": a.get("icon_url"),
                "shot_url": a.get("shot_url"),
                "installed": bool(a.get("installed", False)),
            }
            for a in apps_list
        ]

    def _deserialize_app_list(self, raw_list, installed_set, default_cat="Uncategorized"):
        out = []
        for item in raw_list or []:
            name = str(item.get("name") or "").lower()
            if not _is_valid_pkg_name(name):
                continue
            is_inst = name in installed_set
            cat = _normalize_category_label(item.get("cat") or default_cat)
            cats = [_normalize_category_label(c) for c in (item.get("cats") or [cat]) if _normalize_category_label(c)]
            if cat and cat not in cats:
                cats.insert(0, cat)
            if not cats:
                cats = [cat]
            out.append({
                "name": name,
                "ver": item.get("ver", ""),
                "cat": cat,
                "cats": cats,
                "desc": item.get("desc", ""),
                "icon_url": item.get("icon_url") or f"{BASE_WEB_URL}/icons/{name}.webp",
                "shot_url": item.get("shot_url"),
                "installed": is_inst,
                "checked": is_inst,
            })
        return out

    def _save_cache(self):
        try:
            payload = {
                "updated_at": time.time(),
                "engine": self.cli_cmd,
                "catalog_source": self.catalog_source,
                "show_category_icons": self.show_category_icons,
                "web_category_order": self.web_category_order,
                "cli_category_order": self.cli_category_order,
                "apps_dir": self.apps_dir,
                "web_apps": self._serialize_app_list(self.web_apps),
                "cli_apps": self._serialize_app_list(self.cli_apps),
            }
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except OSError:
            pass

    def _sync_active_catalog_from_cache(self, rescan_installed=False):
        if rescan_installed:
            self._rescan_installed_for_current_engine()
        if self.catalog_source == "cli_only":
            self.apps = self.cli_apps
        else:
            self.apps = self.web_apps
        self.current_cat = "All"
        self._populate_categories()
        self._refresh_list()

    def _load_cached_or_initial_data(self):
        data = {}
        if os.path.isfile(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                saved_eng = data.get("engine")
                if saved_eng in ("appman", "am") and not self._first_run_missing_engine:
                    self.cli_cmd = saved_eng
                saved_src = data.get("catalog_source", "web_only")
                if saved_src in ("cli_only", "web_only"):
                    self.catalog_source = saved_src
                if isinstance(data.get("show_category_icons"), bool):
                    self.show_category_icons = data["show_category_icons"]
                elif isinstance(data.get("show_category_emojis"), bool):
                    self.show_category_icons = data["show_category_emojis"]
                if isinstance(data.get("web_category_order"), list):
                    self.web_category_order = [str(c) for c in data["web_category_order"]]
                elif isinstance(data.get("site_category_order"), list):
                    self.web_category_order = [str(c) for c in data["site_category_order"]]
                if isinstance(data.get("cli_category_order"), list):
                    self.cli_category_order = [str(c) for c in data["cli_category_order"]]
            except Exception:
                data = {}

        self.apps_dir = detect_apps_directory(self.cli_cmd)
        installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)

        if data:
            web_raw = data.get("web_apps") if "web_apps" in data else data.get("apps", [])
            cli_raw = data.get("cli_apps", [])
            self.web_apps = self._deserialize_app_list(web_raw, installed_set, "Uncategorized")
            self.cli_apps = self._deserialize_app_list(cli_raw, installed_set, "Uncategorized")
            if not self.cli_category_order:
                self.cli_category_order = list(CLI_BASIC_CATEGORIES)
            self._sync_active_catalog_from_cache(rescan_installed=False)
            self.lbl_status.set_text(
                f"Loaded {len(self.apps)} cached apps ({len(installed_set)} installed)."
            )
        else:
            self.web_apps = [
                {
                    "name": name,
                    "ver": "",
                    "cat": "Uncategorized",
                    "cats": ["Uncategorized"],
                    "desc": f"Installed AppImage in {self.apps_dir}.",
                    "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                    "shot_url": None,
                    "installed": True,
                    "checked": True,
                }
                for name in sorted(installed_set)
            ]
            self.cli_apps = list(self.web_apps)
            self.cli_category_order = list(CLI_BASIC_CATEGORIES)
            self._sync_active_catalog_from_cache(rescan_installed=False)
            self.lbl_status.set_text("No cached catalog yet. Press Refresh (Ctrl+R) to fetch.")

        if self._first_run_missing_engine:
            self._log("[first-run] Neither appman nor am found; opening Settings to choose an engine.")
            self.lbl_status.set_text(
                "No engine detected. Choose appman or am in Settings to install."
            )
            GLib.idle_add(self._prompt_missing_engine_settings)

    def _ordered_category_names(self):
        ordered = ["All"]
        source_order = (
            self.cli_category_order if self.catalog_source == "cli_only" else self.web_category_order
        )
        for c in source_order:
            norm = _normalize_category_label(c)
            if norm and norm not in ordered:
                ordered.append(norm)
        present = set()
        for a in self.apps:
            for c in (a.get("cats") or [a.get("cat") or "Uncategorized"]):
                norm = _normalize_category_label(c)
                if norm:
                    present.add(norm)
        for c in sorted(present):
            if c not in ordered:
                ordered.append(c)
        return ordered

    def _build_category_row_widget(self, cat_name):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_margin_top(5)
        box.set_margin_bottom(5)

        if self.show_category_icons:
            icon_name = resolve_icon_name(_icon_candidates_for_category(cat_name))
            if icon_name:
                img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
                box.pack_start(img, False, False, 0)
            else:
                emo = Gtk.Label(label=_emoji_for_category(cat_name))
                box.pack_start(emo, False, False, 0)

        lbl = Gtk.Label(label=cat_name, xalign=0)
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        box.pack_start(lbl, True, True, 0)
        return box

    def _populate_categories(self):
        prev_cat = self.current_cat
        for child in list(self.cat_list.get_children()):
            self.cat_list.remove(child)

        cats = self._ordered_category_names()
        for c in cats:
            row = Gtk.ListBoxRow()
            row._cat_name = c
            row.add(self._build_category_row_widget(c))
            self.cat_list.add(row)
        self.cat_list.show_all()

        target_idx = cats.index(prev_cat) if prev_cat in cats else 0
        target_row = self.cat_list.get_row_at_index(target_idx)
        if target_row:
            self.cat_list.select_row(target_row)

    def _refresh_list(self):
        self._updating_list = True
        q = self.ent_search.get_text().strip().lower()
        only_inst = self.btn_installed.get_active()
        selected_cat = (self.current_cat or "All").strip()
        selected_cat_low = selected_cat.lower()
        self.store.clear()

        rows = [
            a for a in self.apps
            if (
                q
                or selected_cat_low == "all"
                or any(
                    (c or "Uncategorized").strip().lower() == selected_cat_low
                    for c in (a.get("cats") or [a.get("cat") or "Uncategorized"])
                )
            )
            and (not only_inst or a["installed"])
            and (not q or q in a["name"].lower() or q in (a.get("desc") or "").lower())
        ]

        for a in rows:
            self.store.append([a["checked"], a["name"]])
        self._updating_list = False

    def _on_cat_selected(self, _listbox, row):
        if row is None or self.busy:
            return
        cat_name = getattr(row, "_cat_name", None)
        if cat_name:
            self.current_cat = cat_name
            self._refresh_list()

    def _on_toggle_cell(self, _renderer, path):
        if self.busy:
            return
        it = self.store.get_iter(path)
        name = self.store.get_value(it, 1)
        new_val = not self.store.get_value(it, 0)
        self.store.set_value(it, 0, new_val)
        for a in self.apps:
            if a["name"] == name:
                a["checked"] = new_val
                break

    def _download_cached_media(self, url, target_dir, prefix):
        if not url:
            return None
        parsed = urllib.parse.urlparse(url)
        ext = os.path.splitext(parsed.path)[1].lower()
        if ext not in (".avif", ".webp", ".png", ".jpg", ".jpeg"):
            ext = ".webp"
        safe_prefix = re.sub(r"[^a-z0-9._-]", "_", prefix.lower())
        local_path = os.path.join(target_dir, f"{safe_prefix}{ext}")
        if os.path.isfile(local_path) and os.path.getsize(local_path) > 0:
            return local_path
        try:
            data = fetch_url_bytes(url, timeout=10)
            if not data:
                return None
            with open(local_path, "wb") as f:
                f.write(data)
            return local_path
        except Exception:
            return None

    def _load_pixbuf_scaled(self, file_path, max_w, max_h):
        pb = _decode_pixbuf_with_fallbacks(file_path)
        if not pb:
            return None
        try:
            w, h = pb.get_width(), pb.get_height()
            scale = min(max_w / max(1, w), max_h / max(1, h), 1.0)
            if scale < 1.0:
                pb = pb.scale_simple(max(1, int(w * scale)), max(1, int(h * scale)), GdkPixbuf.InterpType.BILINEAR)
            return pb
        except Exception:
            return None

    def _find_cached_file_by_prefix(self, folder, prefix):
        if not os.path.isdir(folder):
            return None
        safe_prefix = re.sub(r"[^a-z0-9._-]", "_", prefix.lower())
        for ext in (".avif", ".webp", ".png", ".jpg", ".jpeg"):
            cand = os.path.join(folder, f"{safe_prefix}{ext}")
            if os.path.isfile(cand) and os.path.getsize(cand) > 0:
                return cand
        return None

    def _update_description_media_async(self, app):
        self.img_app.set_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        self._current_shot_path = None
        self.img_shot.clear()
        self.shot_event_box.hide()

        app_name = app["name"]
        icon_url = app.get("icon_url") or f"{BASE_WEB_URL}/icons/{app_name}.webp"
        shot_url = app.get("shot_url")
        cached_shot = self._find_cached_file_by_prefix(SHOTS_CACHE_DIR, app_name)

        alloc_w = self.txt_desc.get_allocation().width
        shot_max_w = max(220, alloc_w - 12 if alloc_w > 40 else 340)
        shot_max_h = 180

        def worker():
            local_icon = self._download_cached_media(icon_url, ICONS_CACHE_DIR, app_name)
            icon_pb = self._load_pixbuf_scaled(local_icon, 48, 48)
            if icon_pb and self.selected_name == app_name:
                GLib.idle_add(self.img_app.set_from_pixbuf, icon_pb)

            shot_file = cached_shot
            if not shot_file:
                target_shot_url = shot_url
                if not target_shot_url:
                    try:
                        disc_icon, disc_shot = extract_media_urls_from_app_page(app_name)
                        if disc_icon and not app.get("icon_url"):
                            app["icon_url"] = disc_icon
                        if disc_shot:
                            app["shot_url"] = disc_shot
                            target_shot_url = disc_shot
                    except Exception:
                        target_shot_url = None
                if target_shot_url:
                    shot_file = self._download_cached_media(target_shot_url, SHOTS_CACHE_DIR, app_name)

            if shot_file and self.selected_name == app_name:
                shot_pb = self._load_pixbuf_scaled(shot_file, shot_max_w, shot_max_h)
                if shot_pb and self.selected_name == app_name:
                    def _show_shot():
                        if self.selected_name == app_name:
                            self._current_shot_path = shot_file
                            self.img_shot.set_from_pixbuf(shot_pb)
                            self.img_shot.show()
                            self.shot_event_box.show()
                            self.shot_event_box.queue_draw()
                    GLib.idle_add(_show_shot)

        threading.Thread(target=worker, daemon=True).start()

    def _on_pkg_selected(self, selection):
        if self._updating_list or self.busy:
            return
        model, it = selection.get_selected()
        if not it:
            return
        name = model.get_value(it, 1)
        self.selected_name = name
        app = next((a for a in self.apps if a["name"] == name), None)
        if not app:
            return

        ver_str = f"  ({app['ver']})" if app.get("ver") else ""
        self.lbl_title.set_text(f"{app['name']}{ver_str}")
        self.lbl_cat.set_text(format_category_label(app.get("cat") or "Uncategorized", self.show_category_icons))
        self.txt_desc.get_buffer().set_text(app.get("desc") or "")
        self._update_description_media_async(app)

    def _set_terminal_open(self, open_state):
        self.btn_term.handler_block(self._term_sig)
        self.btn_term.set_active(open_state)
        self.btn_term.handler_unblock(self._term_sig)
        self.revealer.set_reveal_child(open_state)

    def _on_term_toggled(self, btn):
        self.revealer.set_reveal_child(btn.get_active())
        if btn.get_active():
            self.ent_term_input.grab_focus()

    def _log(self, msg):
        end_iter = self.term_buf.get_end_iter()
        self.term_buf.insert(end_iter, msg + "\n")
        self.txt_term.scroll_to_iter(self.term_buf.get_end_iter(), 0.0, False, 0.0, 0.0)

    def _set_busy(self, state):
        self.busy = state
        for w in (
            self.btn_refresh, self.btn_upgrade, self.btn_undo, self.btn_apply,
            self.btn_installed, self.ent_search, self.cat_list, self.tree,
            self.btn_settings, self.btn_about, self.btn_self_update
        ):
            w.set_sensitive(not state)
        self._apply_busy_css()

    def _on_undo(self, _btn):
        changed = 0
        for a in self.apps:
            if a["checked"] != a["installed"]:
                a["checked"] = a["installed"]
                changed += 1
        self._refresh_list()
        if changed:
            self.lbl_status.set_text(f"Reverted {changed} pending selection(s).")
        else:
            self.lbl_status.set_text("No pending selections to revert.")

    def _query_cli_catalog(self, env):
        cli_apps = {}
        if not shutil.which(self.cli_cmd):
            GLib.idle_add(self._log, f"  [{self.cli_cmd} not found in PATH]")
            return cli_apps

        GLib.idle_add(self._log, f"$ {self.cli_cmd} -l")
        try:
            proc = subprocess.Popen(
                [self.cli_cmd, "-l"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
                bufsize=0,
            )
            last_name = None
            line_count = 0
            if proc.stdout:
                for raw_line in iter(proc.stdout.readline, b""):
                    line_count += 1
                    text_line = decode_cli_bytes(raw_line).rstrip("\r\n")
                    last_name = parse_cli_list_line(text_line, cli_apps, last_name)
                    if line_count % 250 == 0:
                        GLib.idle_add(
                            self.lbl_status.set_text,
                            f"Running {self.cli_cmd} -l... ({len(cli_apps)} apps found)"
                        )
            proc.wait(timeout=30)
            GLib.idle_add(self._log, f"  [parsed {len(cli_apps)} entries from {line_count} lines]")
        except Exception as exc:
            GLib.idle_add(self._log, f"  [{self.cli_cmd} -l error: {exc}]")
        return cli_apps

    def _check_self_update_in_worker(self):
        try:
            result = check_remote_script_update(APP_VERSION, GITHUB_SCRIPT_RAW_URL)
        except Exception as exc:
            GLib.idle_add(self._log, f"  [update check note: {exc}]")
            return

        def _apply_badge():
            if result:
                remote_ver, raw_bytes = result
                self._pending_script_version = remote_ver
                self._pending_script_bytes = raw_bytes
                self.btn_self_update.set_tooltip_text(
                    f"Upgrade Agouti Manager to v{remote_ver} (current: v{APP_VERSION})"
                )
                self.btn_self_update.show()
                self._log(f"[update] New version available on GitHub: v{remote_ver}")
            else:
                self._pending_script_version = None
                self._pending_script_bytes = None
                self.btn_self_update.hide()

        GLib.idle_add(_apply_badge)

    def _on_refresh(self, _btn):
        pruned = prune_old_cache_files(CACHE_MAX_AGE_DAYS)
        self.apps_dir = detect_apps_directory(self.cli_cmd)
        source_mode = self.catalog_source
        self._set_busy(True)
        self._start_progress_pulse()
        self.lbl_status.set_text(
            f"Refreshing {'appman / am -l' if source_mode == 'cli_only' else 'website'} catalog..."
        )
        if pruned:
            self._log(f"[cache] Pruned {pruned} file(s) older than {CACHE_MAX_AGE_DAYS} days.")

        def worker():
            installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)
            env = non_interactive_env()

            def ui_status(msg):
                GLib.idle_add(self.lbl_status.set_text, msg)

            def ui_log(msg):
                GLib.idle_add(self._log, msg)

            updated_web_apps = None
            updated_web_cats = None
            updated_cli_apps = None
            updated_cli_cats = None

            if source_mode == "cli_only":
                cli_map = self._query_cli_catalog(env)
                existing_by_name = {a["name"]: a for a in self.cli_apps}
                for name in installed_set:
                    if name not in cli_map and _is_valid_pkg_name(name):
                        cat = classify_cli_package_category(name, "")
                        cli_map[name] = {
                            "name": name,
                            "ver": "",
                            "cat": cat,
                            "cats": [cat],
                            "desc": f"Installed AppImage in {self.apps_dir}.",
                            "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                            "shot_url": None,
                        }
                merged_cli = []
                for name in sorted(cli_map.keys()):
                    item = cli_map[name]
                    old = existing_by_name.get(name, {})
                    is_inst = name in installed_set
                    desc = item.get("desc") or old.get("desc", "")
                    cat = classify_cli_package_category(name, desc)
                    merged_cli.append({
                        "name": name,
                        "ver": item.get("ver") or old.get("ver", ""),
                        "cat": cat,
                        "cats": [cat],
                        "desc": desc,
                        "icon_url": item.get("icon_url") or old.get("icon_url") or f"{BASE_WEB_URL}/icons/{name}.webp",
                        "shot_url": item.get("shot_url") or old.get("shot_url"),
                        "installed": is_inst,
                        "checked": is_inst,
                    })
                updated_cli_apps = merged_cli
                updated_cli_cats = list(CLI_BASIC_CATEGORIES)
            else:
                try:
                    ordered_cats, slug_to_cat, web_map = discover_site_categories_and_apps(
                        status_cb=ui_status, log_cb=ui_log
                    )
                    existing_by_name = {a["name"]: a for a in self.web_apps}
                    for name in installed_set:
                        if name not in web_map and _is_valid_pkg_name(name):
                            web_map[name] = {
                                "name": name,
                                "ver": "",
                                "cat": slug_to_cat.get(name) or "Uncategorized",
                                "cats": [slug_to_cat.get(name) or "Uncategorized"],
                                "desc": f"Installed AppImage in {self.apps_dir}.",
                                "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                                "shot_url": None,
                            }
                    merged_web = []
                    for name in sorted(web_map.keys()):
                        item = web_map[name]
                        old = existing_by_name.get(name, {})
                        is_inst = name in installed_set
                        raw_cat = slug_to_cat.get(name) or item.get("cat") or old.get("cat") or "Uncategorized"
                        cat_val = _normalize_category_label(raw_cat)
                        cats_list = [
                            _normalize_category_label(c)
                            for c in (item.get("cats") or old.get("cats") or [cat_val])
                            if _normalize_category_label(c)
                        ]
                        if cat_val and cat_val not in cats_list:
                            cats_list.insert(0, cat_val)
                        if not cats_list:
                            cats_list = [cat_val]
                        merged_web.append({
                            "name": name,
                            "ver": item.get("ver") or old.get("ver", ""),
                            "cat": cat_val,
                            "cats": cats_list,
                            "desc": item.get("desc") or old.get("desc", ""),
                            "icon_url": item.get("icon_url") or old.get("icon_url") or f"{BASE_WEB_URL}/icons/{name}.webp",
                            "shot_url": item.get("shot_url") or old.get("shot_url"),
                            "installed": is_inst,
                            "checked": is_inst,
                        })
                    updated_web_apps = merged_web
                    updated_web_cats = ordered_cats
                except Exception as exc:
                    ui_log(f"  [website catalog note: {exc}]")

            self._check_self_update_in_worker()

            def finish_ui():
                if updated_web_apps is not None:
                    self.web_apps = updated_web_apps
                    if updated_web_cats:
                        self.web_category_order = updated_web_cats
                if updated_cli_apps is not None:
                    self.cli_apps = updated_cli_apps
                    if updated_cli_cats:
                        self.cli_category_order = updated_cli_cats

                self.apps = self.cli_apps if self.catalog_source == "cli_only" else self.web_apps
                self._save_cache()
                self._populate_categories()
                self._refresh_list()
                self._set_busy(False)
                self._stop_progress_pulse(1.0)
                self._log("Catalog refresh complete.")
                self.lbl_status.set_text(
                    f"Ready. {len(self.apps)} apps ({len(installed_set)} installed)."
                )
                GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)

            GLib.idle_add(finish_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _run_cli_sequence(self, commands, on_complete):
        self._set_busy(True)
        self._start_progress_pulse()

        def worker():
            total = max(1, len(commands))
            for idx, (args, status_msg, apply_state_fn) in enumerate(commands):
                cmd_str = " ".join(args)
                GLib.idle_add(self._log, f"$ {cmd_str}")
                GLib.idle_add(self.lbl_status.set_text, f"[{idx + 1}/{total}] {status_msg}")

                if not shutil.which(args[0]):
                    GLib.idle_add(self._log, f"  [{args[0]} not found in PATH]")
                    GLib.idle_add(self._stop_progress_pulse, (idx + 1) / total)
                    GLib.idle_add(self._start_progress_pulse)
                    continue

                try:
                    rc = self._run_interactive_command(args, use_bash_c=False)
                except Exception as exc:
                    GLib.idle_add(self._log, f"  [error launching {cmd_str}: {exc}]")
                    rc = 1

                if rc != 0:
                    GLib.idle_add(self._log, f"  [command exited with status {rc}]")
                if apply_state_fn and rc == 0:
                    GLib.idle_add(apply_state_fn)

                GLib.idle_add(self._stop_progress_pulse, (idx + 1) / total)
                if idx + 1 < total:
                    GLib.idle_add(self._start_progress_pulse)

            def finalize():
                self._rescan_installed_for_current_engine()
                self._save_cache()
                self._log("Done.")
                self.lbl_status.set_text("Ready.")
                self._set_busy(False)
                self._stop_progress_pulse(1.0)
                GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)
                self._refresh_list()
                if on_complete:
                    on_complete()

            GLib.idle_add(finalize)

        threading.Thread(target=worker, daemon=True).start()

    def _on_upgrade(self, _btn):
        installed = [a for a in self.apps if a["installed"]]
        if not installed:
            self.lbl_status.set_text("No installed AppImages to upgrade.")
            return
        steps = [
            ([self.cli_cmd, "-u"], f"Upgrading installed AppImages ({self.cli_cmd} -u)...", None)
        ]
        self._run_cli_sequence(steps, None)

    def _confirm_apply_changes(self, to_install, to_remove):
        dlg = Gtk.Dialog(title="Confirm Changes", transient_for=self, modal=True, flags=0)
        btn_ok = _make_action_button("OK", "✓", ["emblem-ok", "object-select", "gtk-ok"])
        btn_cancel = _make_action_button("Cancel", "❌", ["window-close", "process-stop", "gtk-cancel"])
        dlg.add_action_widget(btn_ok, Gtk.ResponseType.OK)
        dlg.add_action_widget(btn_cancel, Gtk.ResponseType.CANCEL)

        area = dlg.get_content_area()
        area.set_border_width(14)
        area.set_spacing(10)

        lbl_inst_hdr = Gtk.Label(xalign=0)
        lbl_inst_hdr.set_markup("<b>Packages to install:</b>")
        area.pack_start(lbl_inst_hdr, False, False, 0)

        inst_text = ", ".join(a["name"] for a in to_install) if to_install else "None"
        lbl_inst = Gtk.Label(label=inst_text, xalign=0, margin_start=12)
        lbl_inst.set_line_wrap(True)
        lbl_inst.set_max_width_chars(56)
        area.pack_start(lbl_inst, False, False, 0)

        lbl_rem_hdr = Gtk.Label(xalign=0)
        lbl_rem_hdr.set_markup("<b>Packages to remove:</b>")
        area.pack_start(lbl_rem_hdr, False, False, 0)

        rem_text = ", ".join(a["name"] for a in to_remove) if to_remove else "None"
        lbl_rem = Gtk.Label(label=rem_text, xalign=0, margin_start=12)
        lbl_rem.set_line_wrap(True)
        lbl_rem.set_max_width_chars(56)
        area.pack_start(lbl_rem, False, False, 0)

        dlg.show_all()
        resp = dlg.run()
        dlg.destroy()
        return resp == Gtk.ResponseType.OK

    def _on_apply(self, _btn):
        to_install = [a for a in self.apps if a["checked"] and not a["installed"]]
        to_remove = [a for a in self.apps if not a["checked"] and a["installed"]]
        if not to_install and not to_remove:
            self.lbl_status.set_text("No pending changes.")
            return

        if not self._confirm_apply_changes(to_install, to_remove):
            self.lbl_status.set_text("Apply cancelled.")
            return

        steps = []
        for app in to_install:
            def mark_installed(target=app):
                target["installed"] = True
                target["checked"] = True
            steps.append((
                [self.cli_cmd, "-i", app["name"]],
                f"Installing {app['name']}...",
                mark_installed,
            ))

        for app in to_remove:
            def mark_removed(target=app):
                target["installed"] = False
                target["checked"] = False
            steps.append((
                [self.cli_cmd, "-r", app["name"]],
                f"Removing {app['name']}...",
                mark_removed,
            ))

        self._run_cli_sequence(steps, None)


if __name__ == "__main__":
    win = AgoutiGtkWindow()
    win.show_all()
    Gtk.main()
