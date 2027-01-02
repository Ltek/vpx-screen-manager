#!/usr/bin/env python3
"""VPX Screen Manager: the page in the browser (``run_screen_manager.bat`` with no options opens it).

A small server on 127.0.0.1 only, the way the VPX Migration Wizard does it: one page; every action is a POST that
carries the page's token; the page pings the server and the server stops by itself a minute after the page is closed
(never while a scan runs).  Scan runs in the background and reports its progress; Apply, Undo and Launch act on the
tables you tick; Update downloads the newest build, and the app restarts on the same port to install it
(``run_screen_manager.bat`` copies the new files before Python starts).  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import argparse
import json
import re
import os
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import fitter_health as health
import fitter_guide as guide
import fitter_ini as ini_file
import fitter_lastrun as lastrun
import fitter_loop as loop
import fitter_tables as alltables
import fitter_media as media
import fitter_popper as popper_app
import fitter_views
import fitter_medialoop as ml
import fitter_screens as screens
import fitter_selfupdate as upd
import fitter_serve as mserve
import vpx_screen_manager as core
from fitter_version import VERSION

LOGO_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAFAAAABQCAYAAACOEfKtAAAsIUlEQVR42q2dd5ydVZ3/3+c85daZOy2TSTLpIaSShIRQQu+gQEAQRZp93VVhXde1roC6tt11XWBFRIRFf2JBgiIEiIGEABISQkiHkEzKpE2f259yzu+P57l37p2SBNz7eg1M5t55yuf5nm/5fD/fM4Kjvq4z4Hd+6V8tE+bPUsgzPcc5BfQMDS1SiHrP923DMCKmadhaazQghjnaSD8/1vsajQjf0VoDIIQAHfwOIvg9DYgRDlJ+Xwh8z3Nd389bhuFqTbeQ4iCKHcIUaxOG+dKePRu2jYTBcMcd6ecS8McsXBgvHCjcIOBGkIuFEDGtdflGgpsLXkoPfK/1wI0NBmmkC9AjwlrxST3wqRDDqo8KEXxECHHUB1Z+X4hqiLXOCyH/agj9SNxK/3rPnj0FwADUcJcoGPlh0TJh4XWO63wbwXStAa3QWish0Do4dfkWdOlYGgQCLfQIAIkBa6DSWisAKt/8AHha66ObgK4Gpxp4PeQY4SlK/9EVC0AKaQS/pdV20zC+3tH+5mODsRkJQAmoWbNm2Ud6zbu1EJ/Sykdp5YngPVE2MsHAsiodUw9+ykPvsmQdwy1bXfGPalz08KarR14/VW/r4F9VsJaeF6LKqhFoESwmhJCGEAIJ9zfX+5/bunWrU8KoErCqS1q8+NLaQz3yaaX1p5TvelorJRCmRkitB0MSAFJ+fhUXF4AkKj4ZWp8Y+LeuwEFrTWjSFZYX/vYwQImRDLK8Eiuva/DFlax64C1Rhb0wAENrpZTyfF/zqSO9xvKFF16YGuyqK37vOrlw4S6596D7jI84T/muC1jDPfAB3zPo6VUtoZGDgx7286J66emy4Qy5Wq0DhEZc1kd9CRAaoYcu8irfWvkDrV1pWJZh6BdG1fqXbN261S/5RKMy0hRp+glCXjsYvOGXztHWUDWIYhCKQgikNBBSopXGd4o4+RzFXAankMN1CnhuEd918JwCbrGAk88GX4U8ynUBMAwTwzAQQg6cSPB//xLC0Np3wZiaLTImnz7yRIDZVi1K4DWOmblUYTyOVi5g6aP4l8A0Rlpb1VZUTjcESBncqOc4FPNZtFLEaupIjRlP0/hpNLROItU8hnhNPVYkhpAGSmt818Et5HCyvfR3HKS7fQ8de3fSc3AvxUwaaRjYsQSmbYPWKKX+77Crjm+uEIYlhb666+DmZXCdIQAxceLESH8xsQXEZB2sC3lU6xPDL92RLFFIA619Cpk0yvdpGDeZKQvPYsr800iNm4SvBfm+HjLdh8l2HibX10khk8Z1imgNpm0Tq6mltqGZVPMYEvWjsOK1KN+l58Bu2t54hd0bXqb34F4M0yISr0EIgVL+/4HxVQYjlAgsYndtJDt7z549jgAYNX7+LUrph3zP8UMHepSle/wvaZho5ZNL92FFYkw77XzmXrCU+nFTSXe0s3/TWvZuWUfn3nfI9nWiXK8CdIGQEikkpbxTKYXWYJgGsdp6miaewOR5pzF53mJi9aM4vGsHm1c8zjvrXsR3i8RqUggpUb5/3CnQiBF9AEXfMCzDMrjl0L43/1cANIyd86LWYolWvgqTxncPXsVnSlaXS/di2lHmXXINJ1/2QbSGLauWs33Ncrrbd6OVjxWJYloRpGEiZLjcwyzT8xycXBYhZdlvSsNEmgYCgesUcYt5hGHR1DqFE8+8mJlnXozAZ92Tj/Lmc8vQvks0mUIrNTToHM0TjZzY+0KaUgr9UteBzWeJxrFzT/R9fyMQ+b/wGdIw8IpFCvkss899P2fd+PcUc1nWPvYQb/31ebxijkiiBtOy0FqVE1xdUcUIKfAcl8bxU5i68EwKuRzFbJpMbyeZ7iNkezsppvvQyseMRLHsKJ7rUsz2Y8eSTD/jAhZfcwuGabP6l/ew48VniMSTmLY9sjW++1cxHjPmicZxcz7t+/o+lFID4ey9gmeS6+smNbqVy267k4axE1j9yL1sfv5JBJpYTS1aKzyngDQjmFYE3y1WrxMRpDO+65AaM4HJJ52KRmJGYtiJWmK1KeKxOE4hy6G2t9m/9XU6297CK+aJJmsxTJNcfy8IydwLruLsG/+ew7vf5un//iaZ7iPEa+tRvve3+Sa0EkJKhP6UqG+Z8wDwca18HzGC/zsOTysQZHu7mHvRB7jk777CltVPs/Ln/45byBFP1aN8F69YIFLTQN3YE6gZNZ7+w7vp3LURaVoDxwnTnwBEFyefq0q7DStCvLaBVEsroybPoHnSiUTiMQ69vYkdL6+g50AbsWQKw46Q7ekkkkhx3se+wPTTL+SZn3ybbaueJFnXGJQaGrTy0EoNXMPxAegLYRgSfiYax560Wil1llb+e7JAISRa+RSyGS7+hzuYddYlPPHDL7Hz1ZUk6puQ0sDJZ4jWNtI0eR6RRC2Zrnb6D+3BzaeRhgyfqcbziviui/JddJiKCCFDnyqRpoVhmhCC6ztFhGHROH4K0045h3Ez59O5bzdvPP0oPQfaSNY1oZRPpruT6WdczBVf/C5vrljGX+7/N2K19SjPJZJspGbUeDrbNiINc/jCYKiNKiGkNCWrRUPLnLc1elqYvryrNFRIifJcPN/num/eR6ymjke/8UkK/V3E6xpx81mQJqOnnUyiaRx9B3bSs287vutg2lGUVji5HL7vEYknqGlqoW7MJFKjWojWpDCsCKBxC3mcbB99HQfpbm8j3XkQt5jHsqPYsRjK9ylks0RrUsw863Kmn3YBe7esY90TD4HvEautJ93dSbKhmevuvJ/uQ/tY9p3PUdPQQuv8izi8/WVyPQeCrOH40jONEELCW6Jh7JwO5aum46Drhlie77toDR/53i/J9HXy2J2fwbIjWNEYxWwfyaYJtMw4jWz3QY7sfB3lO1iROG6hQCHbT7KxmSmLzmH6orOpGzcZJUyKuTTFTB9uLovnFEAIrGiMeE0tVjyJNKP4xRy9+3exa8Madr/xErm+LqLJWkzTJtffQzTZwKKlt9AydSYv/+YntG9dT7KxGSefw3ddln7tHuKxOC/+/jf0tm8l33MAw4oMD97wLlIH9iM6RGr0zD4hZG1QXFYDOBKiQgi0VriOw00//DV9h9t57DufI15bh5ACN59l9PRTSLVMYf+WNWS7DxKJJfFdh0I2w9gT5jD/sutpmbGQfH83B7etZ9/W1+nY8zbZrsM4hWx5CZdKASENrGiMZP1omifPYNJJpzB25gJkLMG+ja/w5vLf0NH2Vpj7GWR6u2idtZAlH/4Hdq1fzfo/PkyyrhGnkAMZ5ZYfPopX7OWhf76BWDw5PGV2lFwGIYTWql/UjZ6VF4LoSJarh+G9hJTk+nu5/tsPon2f3/zrJ0ikGtBofKfAxAUXIwyTPa8/hxBg2lEyPZ2kRrdy5o23MXXuQt55/WVef+b3HHprA24hjxWJE02msBMprGgCI8wNQeN7Hr6bw8nncLJ9FHNpPCePHU0yZsYC5l96HVPnn8LODa/y4i/vIdPRTrJhFPlMH8IwuejT36CYzbLi/rtINY9n7OxzaHv9OS6//U6Uliy761MkUg3VJeAxgrMQAqVVXjSPn6eKRUcMZlCOlqqkezq49B++xbiZ83no9uuIJhIIwHMdJp1yOU6un/2bVmHHkmjfp5hLs/CqW1h05a28/deVvLbs5/QcaMOyI8QbRpOobyFa04BhxdHKw3OLKLeIUl4YQEwMK4JpR5DSxC3myPcdJtN5gFzPEXzl0zRhOqdc81EmnXw2ax97gDeefIRoTQqEINfbzZIbPkfDmIlsXv0CfQd3kO3ej+v63Pyjx9i/eS0rfnIXyYZRg1Kco7DZWmPbFqJ5/DxdLDocG0CNMExyfT3MuWApF37iK/zsM1fgFXMYlo1XzDF58fvIp3tp37yaWE09xVwaIxJn6Zf+k5r6Jp66+1/Zu+kVrGiUVMtk6sfNxLDj5HsPku0+QDHbi+/kgxpWa7So4P2EQBomph0jWtMQgF7bhFfM07N/O32H23ALBcafdAbvu/1b9B85yLLv/yPKczAtE9eB93/hP1Behid+eDs19aNwCwXsRA0fv+ePPPM/d7JjzVNBdD5Gsl2iAmzLRDS3ztNF59gABs0Yl2htIx/98R/44w++QNvGl4nV1lHMpJm08BJ812HfxpXEapvI9XdRP3Yi193xc9557QVW/vx7KK9IsmksjRNnY5gWfQd3ke7Yj+8VgjRFmiDlyJFMa7RWKN8Pq5A4tc2TSLVMwsn109m2hWzPEaxonAv+7l8ZO3MRv/vGzTi5PJMWXsw7f32KxR+4FdOO8sIvvkdt42iyPZ1MXngOl9z2bzzyj9fgZvuRplWujPQIACoVAGgkalvu8H2FPAaA0jDIZ9Jc/dW7adv4V15b9osgsmX7GH3CIiLxFHs3rCCaTJFP99A86UQ+8u0HWfv4L3jhoR9gWiajpsynZfqp9B/ezaEdr1JMdyENA2lYCGkcNQcQFQ9SGiaGaYFWZHsP03doN3ashpYTTw2us+cQW194Eisa5323fYd0T5q29c8ihcs761Yz5/ylJFJN7N30KsnGZg7s2ED9uMnMOvdKNj33e+xYoqq0HKn/YZhyAEAhxdHBS/cx+9wrmH325Tz2nc8STSTx3SLxuhaap55M27qnMO0IbrFAqnkcH/rWg2x5cSWv/O6n2NEYY2adTry2gb1vriTTtS/wZ4Z5XEWUGNmpYJgWUhqku9rJdrUzasp8orUN5PuOcOjtrTS0nsiCS65g08o/4OZzRGIxdm94mSUf/ixH2naQ6T5MNFFL2xtrOPsjnyPTfYTDO7dgRWIDIIrhz24YBkYi1XJHUAaP9MHAkBVw1Zd+xMuP/oSDb72JHY2hfI8J8y/k4I5XcQuZEtrc+u+PsnbZw7zy+59ywmmXkxo3A98tsu+NFQg0hhl5T3T80VqIhmnjuwV69m2nrmUaTZPn0jRpFuuW/QwEnPvxr/Lms7/BMEycfIa+zkOc/oFPsH3N01iRKIVMP8V8ltOu/TQbn/0dhmGGmIgqEIN+T+ADTUMGAPq+Gui1DGN9uf5uTrr0Q9S3TuO5n36LeG0dTj7HqGkL8H2Xrj2bsKIJCuk+PvC1/+bwnp08//PvYUcjFDK9KL/I4e1rMSOxd0XGHgtAMSQ1M5CGQe/BndixGrr378B3s+xev5oxM05m1jlXsPm5x4inGujYvY3R0+dR29zK/s2vkahrpH3bBmZdcDVoTfuW17DjCbRW5csd6DmHAJpGJfMshs91lCISr+XUpbey7vEHENpHa4UdryHR0MqRna9jRZNkujuYf9n1NIyZyDP3fpNYqh5p2uT7OunctQkzEg3oq/cI3rBoisFXHhzbisQ48s568n2HkYZJItXAinu/wajxU5l7yfVkeo4Qq61n3RMP0zpzEfFUQ5C+aMX6Jx5i8VU3Y8YSYTQWlTFsCFyySmWgxZBw4xZyjD1xHsX+HnatW0UkWRuSkz7tm1eBUnhOkYaxk1jy4c/zxx99FbRGShPl+2HqEUWrYXq775JGGqxCKLWLB3cutdaYdgwhTbQK0i98nyd/9BVO/dDnqRszKWCHChnW/O+/h2SGTyRRyztrXyDb30fLtLm4hVx143IY+z9mGiOEQJo2QhpBbRo2XXV49UKaeE6R+pYJtJwwl+1rnsKOJQb6EXoYCMKe4pB2Z5imDLDashqYyibPCNhX9kGkNMvtT8OyKWT6OOHMy+lq207vwd2YdgzluQHjLQ2EFGilAlejdQjgYLo9EBQopYnYYR7oOO5QnUn4cvI5TMtCGAZusYA0jMCiSuSNDnyP8j1cpwBa4/tuNXhVSA3TjdUCUEjLJBpPghB4joOTz4bWpUd4wNWFppSSSKIGQlbOzRewIzGEYVDI9WNFonhOPmghmFYVgVvIpvFdp9K2iMSTGJZVHfBCALXS2LaJOSDNEBViIFFu4iy++uPsWv8iR9q2Mvei6+k7vJ/2ra9hReOBtQjQ2kMYkmiilgXvv5lUy3iU7wcn0rrseKmUdOgB7YzWCtOOcmjnm2x+9lG08mmaOIP5l3wYaRj4SlVpaAbLPQQgLZt01yHWP/5TfM9FWhaLr/kEO9YsJ919iPmX38SBba/R074LadlBJhzW9YVMHwsuu4EpC87Cc4pkMxmkYbLp2V/TsXsrZiQ2QG6EErCSnEVqdJVYRA/ymPPfdyt1Yyfh5LPMufhDjJ19Cl4xX904D3vBvu/iuS5e0cEr5HEK+YAAKARfxWwaJ5vGyWVxciE5UMjjFvIU81l8z0NIE9/XLLnpSySax5Pt6cBznKC5XiyUP+8WCjiFAk4xTzE8j1cslO/DjiRYcOXHiNU14jlF5r/vZkZNmoVbyAeaHiGQpkW2p4OFV32CM2/9Mn2dB+lqb2PygrOYff41OLnMEI5ZDFqq5nACFF0RswvZPnzPRQiBk8sELLAcSbohWP3w90A7FT8NZRvSxopEy24BvEGOzEPKBHWjJ6BMj2iiljW/+k92rH4c007gOdkKhZmuUOBR8XOTVHNrcNNCUsj043vBtTjZfpTvDkRPwyTX28nci67jzJv+id9+/UZ2rf0TJ575IRZcfiO//eqH6Nq/k1hNXUVtLCr0iSGAIkwUxTDRrEScUhb/GAjksJmI1hppmrzv9v8kkmrCc4tIaWAYAtOwaH9rI28u/xWGZXHmjbfSNGEavufjKx+tNZFonM7dW1j3xM/RGqRW1DSMwoomOPHsqzhxyeWgKlUHopz8a6VBmmS7D7HuD/fhuwXQYYciXB1Bu0eEJZhJtreTiQvO4n3/+J8s++5naXttJdNOu5pr7niQ5f/1Bdq3vUY81YjvecPmAaXHaOqwJBpqU4HjUqp0AZWSjkFinPAtrRT9He3EHAfPc4Oo5jo0jJ/G7AtvYOPTjyANizkXfYh9b6ymv/MASButFcVIhFxvV/iUPUL9EG6xwIlLrqBu7CTeeekprHiywqmX1GEaYVgU0t2AKkdyXVYjioCA0IHlFbL91LeewBVf/inP3XcXW55/nHGzT2Pp137Gqgf/ja1/+T3JhtH4njui1KN0CaaoWH5Ca3RVHAouUFfIa/UgrV2lhEgrn7WP34cOS0MhJMVchtaTlnDhZ36AFAZSGuT7+3jpt3fT1bYNK5oIhJt+0BmL1qTwfQ9fKZSvkCEEb635My8+fCfxmmZ85Q16ikF/WRgykHWgywouQZAK+b4CaeA5RepaJnLtnb9k3bIHWfvY/9DQegLX3vEwm559lPWP/5RkffOw4JUSBsHAqjUDgAYlueU8TQfLQ1XGFX0UzZEgXltfFpQIKTHtKLFkPbLkjDUIaRCvaaBQNworEi9HOK1VkPgiCIxIBmmR5xNN1pNItRBLNYR8IeUoX5KrqbBKUuXmY+mEQbciCH6S6+/6JfveeJGXH/k+8bpRXPmVB9jz5susevBbJOqbRtbUVIpKKy2wrC0e8C7lMB1UX6XvVaCDFiPn5mUwQjmrUl6gmNIhQKjyMbXv44clVOVBSqJygUahMKRAuQXy6R6EYQwiPIO1YEgDI2JVl16+RmkVHEtrfNfl8i/9jK4D+1h+z1ew4zVc+eWfke3t5Okf3U6spm54CUiFFlJXJbdgloEqwSYGqUBVsFyFEBXWKN5Vuaor68gK9agOv6nQ4A8oWpVGKT+ogFyHmed/mIYJs7AjsQp3okErrFiSTSt+xVurHyOSSKH9IMIrHawgIQ28XD/nffwOOtp388fvfxLDNDnvE3cRjcb5/V03YcfigXB6GGlcmUQYtP601pgiVIYOWNWAwFaXnWVgnqrCGo+nZq06mRqoJpQaHIR0lQBdAK6nUAqi8RrW/fFnvPP6KgzDHFLVazRCSrr37cCwo+UAUk7WBSjlYiWb8J0Cz/34NrTvEasfzQlnXMkLD3ydYqaHZMNovLASGUwY6ArZY+XqFEKEeSDVkt3SCEBws6HZCoH2qxkJfRSOrmyBgrCqCXwRQqP9kJURulpIXiHb1r4OrN8w6Dmwi862reW6Vmsd5qIhV6l8rEiMSKwGrf2Kaw8fimGy+43V7Hz5TxQyvUQTtWQ62nn+Z1/jjBu+zIEd68h2tWNF4mX/J8QwiYuoxCd4OObQGrW6zFK+KiOlVHhTg32gYFhyoDwEocNcLTyHKn0f+IhqMXpYHpasy8lnWHztP3LikqXkM5lAChJqcYIH42PHkuxY/Vs2r3gEO5ZAlKO0QAiJadpsWHYP+XQPZ9zwZaYsvIAnvvsxNq34FQ0TZnHJ5+/lD3d8IHAZYcetsgwoZSKV5XjJ6Zgl6GQ5yy57rbLvKkVfrdTAkh6OZBl2KYuBYETVASvKWT1Y+x8m7hLfdWieOJvu/Tt5Y/lDgaMPZXGEN2qYFumOvRiWFQakUOuvguNIaeIUspx0+aeYdvpS3GwvS276Bs/d81leffT7jP3q/+Ocj36bFT+5nXiqEe37w0xWhL66EkVdKuWqRAmhiZZBG4zIgHqqXD8Pyar1UGdYMecTWKOoMF5dXfmULDb0zfm8Q3/HXg5sXkW0tjGI7JV2oEBaFtKq1rb4IQfpFLJMX7KURUtv4+n/+iTde7dx7befZsH7/4HXl93Nsz/5Ald+9VFmnPsRdqz6JfHUSHngUKclGaEsG0hLdHnUQCuN8jyU76I8Fz/8Un7Fl+eWAaz0DuX8ruSbBoOMrqpzlQojKAZSSISQGHbQXDetKKYVxbKiGFYEIxJBCI323QrnpdG+RqsgN5x/6cd540/3cmTHa0gUK39yG6dc+fdMWngR3fu3s/L+L3LKNf/MqCkn4+T6kdIY4tnFMB7fHKgr9YAliYHloUvphgjmT+xEilhtM5FkfbV+pRTnEbj5dHgzA8ZfCmVCCFCaoZ5goNoJKgkRRm4wDAPTjmMn6rCTDcESq0Q/PLbWPm4+TbXfD8DPZ7Nkug9j2BGsWC0du9/k5Ue/z5k3f5uu/dvYt3EFW557kIv/7m4e+9bV+H5Qy+uKvHc4KzQHIk5lgK62HA0IwyTff5iZZ32Q8XPOC5X3g6TG2seMJNjw5x+z+7U/EomnqgZFxHGJkUuKBF2eJek+vJfpZ1zL2OmLQRoVrMeACxGGpJDp5aWHv0gh3TnwsIQMc8KgYxg05l1iNfVs/svD1I+fzTkf+w+W//ijvLH8flqmncw5t36f5Xd/nFhNQ+VUV1XGOgCgGK7NNeC8fN/Hd4tIYbD2sR/y+pP3ltOJUsQqHzScNfWK2aoSDQRKKxSqIojokUe1Qov1nBwYki3P3s/Ol39XroYGUAuXVXh65Xt4hf6gFRAQ72VyQSuFKD9EjVIu0Zo6Xvn1HVz55d9w2rX/wppf/Ssrf/5F3v/F3zLvsr9n41P3EE+NQleWdmV2OMBLUpWJiXKyWHpZdoTaURNIjZlGrKYJKS2kYWFYUQzTxrQiGJYdOHHTxookkKYV5n3hSaSBkPZAZJPWiGLYUmPLlxZ2bTP1Y04g2TQeaVihIsEOvuzSeW2kGZzbtKJBfyMkTJWw0TpUtxoREGbQ4RYDAUtIwV/uv53JCy/nhDOuJ9d7kFUP/RPzL/00ExdcglsISFU93MBjpQ9kyOCfRPsOB7a9xLyLP830JTcE8ovKZStElV8I9CoJtqx8kB1rfolp1SGEwC1kyXTsRQiJUj59R/bgu4XwwoYbdFLs3biSmWffyIzTrwaM4LrCaqaU6A9MieqAyS5mWfPLL5HrORA02Q+8g+8WkNKk0HMQN9cXNpoGXI5lR0kf2c2Lj3yTWed/jPatL9DZtpH1f/oxM878MO1bX6yqbgY5xECdFTSVhp/J1crHjNWG6YWuChaVc3O6tDwRIaHpUTkRLA0L5YVNG8MOJ8qGiocoJbLKw46lyj6sctJxuKZcQFv5eG6u7CKENCipLqQRQSsf5RchDCwl6YaQEs8pYsVq0L4DYf5pRhIorzBoHDY8vw6aSscEUAiB6+RRnoMdrSAzRUlgrsOmUAytFb6TQ5iRYTJqXZVicCw5nRAhKVCR8ghx1K5cAIYxsjJc+dixQIzrFDMhxVYqciVaeQhp4BSyWFa0ampgSFdOa2zLLBWeI+u4PLdIqnkq0079IEqpoEdsmAgRsCSGFUH5LrWjp3H2LfeghTE0WxrUkRsChGaoYkEHFlSeTjLMsHdrVnxZ5e9l+P8q5rPkhEXQP9FacO5H/4va5sn4bjFwKeFD0lohDBPfdZh55odJNrailTfougc180uJtD6WLtB3WXDRZ0g0jMNzC8GIVrSWKQuvwi1msaNJjuxah5PvZdEV/0Q+0xP4mrCG02GNeXTeS4zI7OhhuxF6UKkzQE4EkhSvXP5IaVLIdHPqNf9CtvcQh3auJRJN4vseo6YuRFrBivGdPKmWqcw9/2O4xRylftFR6tQKbYwYboVoTCtK78Ht7Nn6PDOW3IhbSGNYEQqZThpaT2L01NMpFtJYkTivPnYHE+ecy6QFlwe5GCDNCJFEPZ5T/FsHoY5DqRVEXNcpBBmDYQd67nQnkxddwfiZS3j199/GisRwnTypMdMwIzHcQgbDtHCKOWaedTPvrP8z/R27MazogMvS1cKKgVIOPcRKqzFURGK1bFn1C1qmn0Hj+HkBNS4FW57/KdNPuw4rWoOQAifbx8r//RdOvebrNIyfi++5tM49l9aTzqOmeSJOIVOxFcDfJjLSw/lMwMlnqBt7Iq0nXcC4OedQLGRpnrSAJdd+nZUP/TNOvi9Q/MdqaWidyeG312KYFm4hS8vUxYyedBJbVj1CJJ4KqC3BsLuPiBDFQGCpVJlfG+62DNMi13uQWLKBE05Zyluv/p5ovI5c/2GkaTP55CvY8+YzxJIN9B16m0K6iyUf/Caecji446/07NvG6KnzseMpMp3tCDTSsP5mECs1NMpzUUrRMv1Uko1j2LvxeQqZLiaffAlnXPM11j7xQ9q3rSaSSOEWc0yYfzHd+7eR6wvKO6eQ5bybfkDbG8vZvzUUyGs17NMqGZxhGEgqMn89Ai2lfEU0UcfmlQ8QSTQxddE15NIdxGqa2LnuD6AVs8/5GNneQ0QT9bRtXM6Bt19hwQWfxozUkO3Zz743n8eO1jDp5Muwk/W4xeyAbxTivQEnRDiDlyNWN5pJi65EmhH2bfwLud52oolGTrnsNl5ffi87X3uCWE0jxVw/Y2cuoZjtobd9B3YsSb6/kxln3IAwYmxe9b/EEnXlxtWwZEuZI2RAYHlck0lunu4Db7N46dfZt3UlTr4PO5KkfcdLTD/tBpRS9Ha8w7TTrmHHy7+lc/92Tr/+uzj5fjrbNpLrbkdrRdOEWcTqmoMx/nwG7XvlmbiBGnbgS1R+BZ10lOeglE+0ponmyfNJNrbSs28bnbs34jo5pp9+PUs+eCdrHv0G76z7E8n6MRQy3YyaejLxumb2v7kSKxrHK+SobZrEGR+8ixd//WWK6Q6kaY+sY6zQDxmGDPPAonvsPpEOdHb5dCfzL7md1pln8fS9H8GOJlG+A1gsuf579HXvYusLv0C7BZxCmvpxczj3xh/QtW8Lry77LrnediLJRupbZ1AzaiJeMU+6ax/53iNlq6zm1Ku3QBGGhRVNEK9vIdEQlHjpw+/Qd/Btivk+Eo0TOe3qL1M3eiovPPIleg9sI5psoJjrp3HSXOpaptL2+vJym9VzC1z+uUfZ/cbTbP7LfcRqm445K1JS6UdKifTxzYkMWGIh18/5H70XJ59h9a++QCxRh7QijJ11HpPnXMy2l/4f+7euIJEajZPvx7DjLHzfF2kYP5/tax5m94YncfN9ROL1JBvGEa8fjRWtCcfH8njFLL5bLINZGrSxIvFAuwe4+QzZ3sNku9qDlRCvY/LCq5hx1k107n6N9X/6D3yviB1N4OT6aZqygJrmCezd8GzA9Bgm2f5Ozrv1boSUvPDw54km6quJg6Ml+UoRjUQQ9aNnFzQ68m58j1YKX/lc/KmHOfDWS2x64QGmLHo/B7atxs1nOO2aO+ncv4ktqx4kGg/KwHymi5YTljDvwr/DjibZuf5J9mz8M+mufQhhEImniNY0YMdrMe04pmWHibEoTy+5xRxOrpdCuptirh8hoLZ5MpPnX86k+ZeSS3ezacV9HNn1GtFkfUAA+w5jZ56FFU2wd+NzCCGRhkWu7wiLP/BNmifO49n7bgk6fqVydVi6bWjmIIQoilTzjLSURvLY7coKGl5IfN9BygiXfuZh+nv2sebRrwTNHGmgPI/5l9yGFU3yxjM/ppDpJJZsxCn0o3xF66zzmHLyVcRSLfQfeYcjbevo2LuJdOcenHw/2vdD0XsgZNLCLy/fSLyemsbxNLbOomnyImqbp1DsO8jOdcto374awzCxIgmcfIZITQNjZywh39/BobdfDdgaIcn1d7Doyq8ybsZZPHvfLSivEGQFI+2pMGwkFvjKT4uGltldGhqOOS88aOsi5TpYiXpaTlzC3DNuZO/2F9nw1A+IJOpDxWcvkxdcwaR5l9O28c+0bXwaQxpY0SROPo3yXepaptM66zxGTzkZK1aPUyziZLtx870U8314Tj5oHVpR7HgdkXgD0UQdth0hl+7k4M617N++inTHLqQZwY4m8J0iCEHDxJOoGTWBzt1v0H94F3YsifJcnHyaxdfcRfOkBax44GP4xQzSigUZweBm+kg2pMvzwt2iYcysnVrLqTrg2Y/LESrlEUu10DJjCe1vrsAt5jjn5ntx8r289OiXQHnY8RT5dCeJ+nHMPPMWzGiS3a//iSO7XkUIgR2WUk4xC0hiyQZqGieSap5CItWMGU0GdbcA5bs4uX7S3Qfo72wj072fYqYbQgZcGia+V0QIg9rRU6kbM41CtpfO3a/jOYXgoeX6MMwIS274D6xInFUPfxbth7W8UsMkyoPaNYM6DwIhEHpXMPKvw5F/jl5r6QqKq/mEU+g/tJtCfwfIYJOI0665i8Zxs3npd1+ha99G4qnRKM+hmEszespiJs1/P2g4uPMljrSto5jrxpAWhmmjQ/bF991Q+zLA9ZW1MlKGZG7gH4WQKM/BsGMkmyaQbBiH7xXp3ruVXN8hrEgCgHymk1ETF3H6td+hY+8G1j1xJ4ZpIw1rWCnHsWpIAQphSCl52YinRp2utVgYpt3HVaxKKcl07MN38kjTCh2zye4Nfw501Vd+HSuW4tDOV4L+Q6KBTM9e9m9dSTHfx+gpi2iddRGplhlIw8ZzC3hODt93QKsBBkYa2LEa7GgS045hWtGAlQmfs/JcGsbPpr51Lr7n0LN/Kz37t6B9DzMSw8n3oZVm3oWfY97Fn2frCw+wacXdRGI1ZT7waAqLoy1CKQ1pGsYKUT9m1idR8n4dNA3ku3sUeoBfDbm4YqabmlFTWHTFV4gm6njzLz9l/7aVGIaJHa3Bc/N4ToFYbTMN4+ZSP3Y2idomtFbkMz0Usl24hWCgGjQ9B7fhZHtCnm/wDWvMSALPKeA7eQwrEvJ5aZTyGT/zQuac/xmKmS7WPflvpDt3E002VFv4uwGwLDLVSkpDCiE+I8ZOmntiNudtFEJE3k0hL0a0TiO0qAKT5l/BzDNvoZDpYccrv+LgzjVo5WJHa4Lmk5sP5zKSxGpGEattJpocRSReF/R+7Qh7Nz1Dpntf1QhqFX0UkrPKd3GLGaQZYcwJZ3Li6TcSTdSzdfWDtG18EsuOYlqxiqb8e6B/dGX7VRVNU80Ltn5qmfOiFizRgQDZ+NsrfIkQUMz1YVgxpixYypSTr8L3iuzd8hzt218g2xOQCoYVRRrBLm3a94JGeIX/syKJMlFa2bPRysP3nHLwSDZOZNyMcxk/60KkYbF7wxPsen0ZvpvDjqeGSEreyzZ5IWvvC2FItPdSz+FtZ5U2H7tZKf3wUTcfe084Gmjl4+T7MOwE46afzcSTLiNR30q+7xBH9rxOx94N9Hftwc33ByP+ZaJAhv0RFWpyVFkKJ6SFnWigtnESTRPm0zRhAfHUaDLd+9m76Snad6zGd/PYsdpwj0I1PId4rH0RhqbOlDYfk0Lf0tEebD4mJ06caPc7NZu11lMob39XPd50XJuPjaAALm1/5xYyaKVINk5k9OTFNE9aRLy+FS0EXr6fYrabfP8R8tluivl+lOcgJBhmBDtSg52oJ5ocRTTZRCRej8An072Hw7vXcnjXa2R79iOlxIwkyw/vqNOexxocrdxeOeiDKCGkEIJdNXZ6Trj9XbgB4/i5VylXL9Pa90CYxwKF432aVbu6BVble0U8JxeMS8VqiNe1Uts0mWR9K7Ha0dixFNKMIgwjZF98PDdPMdtLvv8wmZ59pLvayPa24xbSCCGx7HiZRVFaHZvBHrKt3XEZhielYZomS4/s2/REaQNGyiCOnX2/1sYnlXJdENaxAHzvvHI4SBjmlMp38D2nHB2FFOVhmZKaS4fqztLWeoYZCcb+hVFW5A8ZFhoOPFGp69LDAjh8h1K7QlqWwL+/++CWT5cwqxSTylmzrjOO9G5frrQ4rwzi34bU8XrnsppgOMlbWZ9cavKUtNWawWqeYZ+5GMImB/1qoYeogUai8lxpWpZEPz9xjH3J+vVTFPxOVU/OhOdZvPjSmrf37nscxPlaKy9MriXv3QX+ba9B270PbTfrgaml4/Jrojz/cqyIiw7EfUKahkCtnDav9eq1y5enh6olq5pMKFhoNYwp3C2E+WmlfLRSfigckiMFs5IKW5dkbFpXycePsphH/IweYUqocgtjXdUZHXlZlhviZTVexVBHlehU63CLCISUhhQSof37Og9GPw/rXQZtxH3UreBHjZt/ree73wJmDIChlSiPgYgKcZQWg4fvjzbhS8UfFSjv0XLM3ckHPjBIbTEwO6VHAq7iigLNnx4kRyvpJeSAOlptt0zzq0f2b3x8JLd/zD9GMJGJ0d7R8RukEDcJIU9FyNjAJti6irkIpLvHH6X1CBKNisRhWIJIHK0Q09VsynCUnhCiKj2p7HMgyKH5K4JHaqz+R9/LHyOoeFX/KYiJJyyYmc2pM5Xvn4LQJ2qtx0gp6z1f2QJhR2wrqoeZ0S9LYfTAHyFADFq6+ng9aWlWb2DwWlMpyauYOBFD9+4HcByvqNFFy5SOUrobwUE0OyTytUQy/tKet1897j+H8f8BzMmcAw4SIQUAAAAASUVORK5CYII="  # LTek's logo, 80 x 80 (the same as the VPX Migration Wizard's)
OVS_HTML = '<div class="ov box"></div><div class="ov blue popper"></div><div class="ov purple vpx"></div>'
TABLES_STATUS = "tables-status.json"  # next to the app: Inspect's last check
MEDIA_STATUS = "media-status.json"  # next to the app: the Media tab's last scan
GUIDE_STATUS = "guide-status.json"  # next to the app: the Guide's last check
APP_SETTINGS = "dmd-fitter-settings.json"  # next to the app: settings kept between runs (the folder ZIPs are saved to)


def load_app_settings() -> dict[str, Any]:
    try:
        d = json.loads((core.HERE / APP_SETTINGS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def save_app_settings(d: dict[str, Any]) -> None:
    try:
        (core.HERE / APP_SETTINGS).write_text(json.dumps(d, indent=1), encoding="utf-8")
    except OSError:
        pass


IDLE_STOP = 180  # seconds (browsers slow the timers of a background tab to about one a minute) without a ping from the page (and nothing running) before the server stops


# App config: the page's name for each value and where it lives.  Only what you changed is kept; the rest is found again.
CONFIG = {"tables": "tables", "dmddevice": "dmddevice", "origin": "dmd_origin", "ffmpeg": "ffmpeg", "screen": "screen",
          "adjust": "adjust", "aspect": "aspect", "force": "force", "popper": "popper_dir"}
_save_lock = threading.Lock()


class State:
    def __init__(self, a: argparse.Namespace) -> None:
        self.a = a
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.rows: list[dict[str, Any]] = []
        self.job: dict[str, Any] = {"running": False, "n": 0, "total": 0, "table": "", "error": "", "done_at": "", "shown_only": False, "unscanned": 0}
        self.last_ping = time.time()
        self.stop = threading.Event()
        self.restart = False
        self.auto_update = False  # set by serve(): check for an app update when the page first opens
        a.table_settings = core.load_table_settings()
        self.app = load_app_settings()
        # Inspect: the last check, kept between runs so the page opens with it
        self.tables: dict[str, Any] = {"running": False, "n": 0, "total": 0, "table": "", "rows": [], "when": "", "error": ""}
        try:
            saved = json.loads((core.HERE / TABLES_STATUS).read_text(encoding="utf-8"))
            # a check saved by another version may word its items differently: check again instead
            if isinstance(saved, dict) and isinstance(saved.get("rows"), list) and saved.get("version") == VERSION:
                self.tables.update(rows=saved["rows"], when=str(saved.get("when") or ""))
        except (OSError, ValueError):
            pass
        # Media: every table's media on both sides, kept between runs the same way
        self.media: dict[str, Any] = {"running": False, "n": 0, "total": 0, "table": "", "rows": [], "when": "", "error": ""}
        try:
            saved = json.loads((core.HERE / MEDIA_STATUS).read_text(encoding="utf-8"))
            if isinstance(saved, dict) and isinstance(saved.get("rows"), list) and saved.get("version") == VERSION:
                self.media.update(rows=saved["rows"], when=str(saved.get("when") or ""))
        except (OSError, ValueError):
            pass
        # Guide: what each front end lacks, table by table
        self.guide: dict[str, Any] = {"running": False, "n": 0, "total": 0, "table": "", "rows": [], "when": "", "error": ""}
        try:
            saved = json.loads((core.HERE / GUIDE_STATUS).read_text(encoding="utf-8"))
            if isinstance(saved, dict) and isinstance(saved.get("rows"), list) and saved.get("version") == VERSION:
                self.guide.update(rows=saved["rows"], when=str(saved.get("when") or ""))
        except (OSError, ValueError):
            pass
        if not getattr(a, "adjust", None):
            a.adjust = [0, 0, 0, 0]
        self.defaults = {attr: getattr(a, attr, None) for attr in CONFIG.values()}
        for key, value in dict(self.app.get("config") or {}).items():
            try:
                _set_config(self, key, value)
            except (ValueError, TypeError, KeyError):
                pass  # a value an older or newer version wrote

    # the settings the page shows and edits (filled in automatically)
    def settings(self) -> dict[str, Any]:
        a = self.a
        _SCREEN[0] = tuple(a.screen)
        tables = Path(a.tables)
        ddp = core.find_dmddevice(a.dmddevice, tables)
        org = core.dmd_origin(a.dmd_origin, tables, a.vpx_root)
        ff = core.find_ffmpeg(a.ffmpeg, tables) if tables.is_dir() else core.find_ffmpeg(a.ffmpeg)
        given = getattr(a, "popper_dir", "") or ""
        pinup = media.find_popper(tables, given)
        return {
            "tables": str(tables), "tables_ok": tables.is_dir(),
            "popper": str(pinup) if pinup else given, "popper_ok": bool(pinup),
            "dmddevice": str(ddp) if ddp else a.dmddevice, "dmddevice_ok": bool(ddp),
            "origin": f"{org[0]},{org[1]}" if org else a.dmd_origin, "origin_ok": bool(org),
            "ffmpeg": ff or a.ffmpeg, "ffmpeg_ok": bool(ff),
            "screen": f"{a.screen[0]}x{a.screen[1]}", "aspect": a.aspect or "", "adjust": core.global_sides(a), "force": bool(a.force),
            "vpx_root": a.vpx_root,
            "check_at_start": bool(self.app.get("check_at_start")),
            "save_dir": self.app.get("save_dir", ""), "save_dir_ok": bool(self.app.get("save_dir")) and Path(self.app.get("save_dir", "")).is_dir(),
        }


_SCREEN: list[tuple[int, int]] = [(1280, 720)]


def st_screen() -> tuple[int, int]:
    return _SCREEN[0]


def _row_out(r: dict[str, Any]) -> dict[str, Any]:
    f = lambda x: ",".join(str(n) for n in x) if x else ""  # noqa: E731
    return {"table": r["table"], "media": r["media"], "popper": f(r.get("popper")), "popper_from": r.get("popper_from", ""),
            "vpx": f(r.get("vpx_now")), "vpx_from": r.get("vpx_from", ""), "new": f(r.get("new")), "method": (r.get("box") or {}).get("method", ""),
            "sides": (r.get("box") or {}).get("sides", ""), "do": bool(r.get("do")), "note": r.get("note", ""), "preview": r.get("preview", ""),
            "cached": bool(r.get("cached")), "applied_at": core.fmt_stamp(r.get("applied_at", "")), "applied_match": bool(r.get("applied_match")),
            "edited": bool(any(r.get("adj") or []) or r.get("manual") or r.get("use") or (r.get("pick") or "auto") != "auto" or r.get("source_pick") or r.get("no_dmd")),
            "source": r.get("source", ""), "source_auto": r.get("source_auto", ""), "source_pick": r.get("source_pick", ""),
            "sources": r.get("sources") or [], "files": r.get("files") or [], "file": r.get("file", ""),
            "no_dmd": bool(r.get("no_dmd")),
            "can": bool(r.get("new")), "base": r.get("base") or [], "adj": r.get("adj") or [0, 0, 0, 0],
            "manual": r.get("manual") or [], "pick": r.get("pick", "auto"), "use": r.get("use") or "", "window": r.get("window", ""),
            "popper_r": r.get("popper") or [], "vpx_r": r.get("vpx_now") or [], "box_r": core.box_on_screen(r.get("box"), st_screen()) or []}


def _set_config(st: State, key: str, value: Any) -> None:
    a = st.a
    attr = CONFIG[key]
    if key in ("tables", "dmddevice", "origin", "ffmpeg", "screen", "popper"):
        text = str(value).strip()
        if not text:  # emptied: back to what the app finds by itself
            setattr(a, attr, st.defaults[attr])
        else:
            setattr(a, attr, core.parse_size(text) if key == "screen" else text)
    elif key == "aspect":
        v = str(value).strip()
        a.aspect = float(v) if v else None
    elif key == "adjust":
        a.adjust = [int(x or 0) for x in value][:4] if isinstance(value, list) and len(value) == 4 else core.parse_sides(str(value))
        a.grow = 0
    elif key == "force":
        a.force = bool(value)


def _apply_settings(st: State, body: dict[str, Any]) -> None:
    a = st.a
    if "vpx_root" in body:
        a.vpx_root = str(body["vpx_root"]).strip()
    sent = [k for k in CONFIG if k in body]
    if sent:
        shown = st.settings()  # the page sends every box back: only the ones that differ are yours
        saved = dict(st.app.get("config") or {})
        for key in sent:
            value = body[key]
            changed = str(value).strip() != str(shown[key]).strip() if key != "adjust" else value != shown[key]
            if not changed:
                continue
            _set_config(st, key, value)
            if value in ("", None, False, [0, 0, 0, 0]):
                saved.pop(key, None)
            else:
                saved[key] = value
        if saved != (st.app.get("config") or {}):
            st.app["config"] = saved
            with _save_lock:
                save_app_settings(st.app)
    if "adjust" in body:
        with st.lock:
            for r in st.rows:
                if r.get("base"):
                    r["new"] = core.new_rect(r, a)
    if "check_at_start" in body and bool(body["check_at_start"]) != bool(st.app.get("check_at_start")):
        st.app["check_at_start"] = bool(body["check_at_start"])
        with _save_lock:
            save_app_settings(st.app)
    if "save_dir" in body:
        st.app["save_dir"] = str(body["save_dir"] or "").strip()
        with _save_lock:
            save_app_settings(st.app)


def _scan(st: State, only: list[str], new: bool = False, cached_only: bool = False) -> None:
    a = st.a
    try:
        tables = Path(a.tables)
        ff = core.find_ffmpeg(a.ffmpeg, tables)
        if not ff and not cached_only:
            raise OSError("ffmpeg was not found: put ffmpeg.exe in the app's tools folder, or enter its path.")
        dd = core.read_dmddevice(core.find_dmddevice(a.dmddevice, tables))
        org = core.dmd_origin(a.dmd_origin, tables, a.vpx_root)
        a.only = only

        def progress(n: int, total: int, name: str) -> None:
            with st.lock:
                st.job.update(n=n, total=total, table=name)

        prev = core.HERE / "dmd-fitter-preview"
        rows = core.plan(tables, a, ff, prev, progress, dd, org, use_cache=new, cache_only=cached_only)
        for r in rows:
            r["rendered"] = list(r["new"]) if r.get("new") else None
            r["window"] = screens.small_window(tables, Path(r["folder"]), a.vpx_root)[0]
        with st.lock:
            if only:  # a partial scan replaces only its own tables
                names = {r["table"] for r in rows}
                st.rows = [r for r in st.rows if r["table"] not in names] + rows
                st.rows.sort(key=lambda r: r["table"].casefold())
            else:
                st.rows = rows
            st.job.update(error="", done_at=datetime.now().strftime("%H:%M:%S"), shown_only=cached_only,
                          unscanned=int(getattr(a, "unscanned", 0) or 0) if cached_only else 0)
            all_rows = list(st.rows)
        core.write_report(all_rows, prev / core.REPORT, a)
    except Exception as exc:  # noqa: BLE001 - shown on the page
        with st.lock:
            st.job["error"] = str(exc)
    finally:
        with st.lock:
            st.job["running"] = False


def export_zip(st: State, names: list[str] | None = None) -> tuple[str, bytes]:
    """The preview folder as a ZIP for a review: every picture with its red DMD as it is now, and the report.
    ``names``: only those tables, with what it takes to look into them (the grey samples the box is measured on, the
    plain and the marked picture, their report rows and their own settings): small enough to send."""

    import io
    import zipfile

    prev = core.HERE / "dmd-fitter-preview"
    with st.lock:
        rows = [dict(r) for r in st.rows]
    if names is not None:
        want = set(names)
        rows = [r for r in rows if r["table"] in want]
        for r in rows:
            if r.get("preview"):
                core.render_full(prev, r["preview"], r.get("new"), st.a.screen, r.get("popper"), r.get("vpx_now"), r.get("box"))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            rp = prev / "troubleshoot-report.csv"
            core.write_report(rows, rp, st.a)
            z.write(rp, "dmd-fitter-troubleshoot/" + core.REPORT)
            rp.unlink()
            settings = {r["table"]: core._table_entry(st.a.table_settings.get(r["table"])) for r in rows}
            z.writestr("dmd-fitter-troubleshoot/table-settings.json", json.dumps(settings, indent=1))
            z.writestr("dmd-fitter-troubleshoot/app.txt", f"VPX Screen Manager {VERSION}\nscreen {st.a.screen[0]}x{st.a.screen[1]}\n"
                       f"adjust all {core.global_sides(st.a)}\naspect {st.a.aspect or 'whole box'}\nmeasuring {core.fm.ALGO_VERSION}\n")
            for r in rows:
                n = r.get("preview")
                if not n:
                    continue
                for sub, fname in (("", n), (core.BASE_DIR, n), (core.SAMPLE_DIR, n), (core.SAMPLE_DIR, n.replace(".png", ".max.png"))):
                    f = (prev / sub / fname) if sub else (prev / fname)
                    if f.is_file():
                        z.write(f, "dmd-fitter-troubleshoot/" + (sub + "/" if sub else "") + fname)
        tag = rows[0]["table"][:30] if len(rows) == 1 else f"{len(rows)}-tables"
        return f"dmd-fitter-troubleshoot-{core.preview_name(tag)[:-4]}-{datetime.now().strftime('%Y%m%d-%H%M')}.zip", buf.getvalue()
    for r in rows:
        if r.get("preview"):
            core.render_full(prev, r["preview"], r.get("new"), st.a.screen, r.get("popper"), r.get("vpx_now"), r.get("box"))
    with st.lock:
        for r in st.rows:
            r["rendered"] = list(r["new"]) if r.get("new") else None
    core.write_report(rows, prev / core.REPORT, st.a)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(prev.iterdir()) if prev.is_dir() else []:
            if f.is_file():
                z.write(f, f"dmd-fitter-preview/{f.name}")
        sd = prev / core.SAMPLE_DIR  # the grey pictures each table is measured on: what a review needs to check the detection
        for f in sorted(sd.iterdir()) if sd.is_dir() else []:
            if f.is_file():
                z.write(f, f"dmd-fitter-preview/{core.SAMPLE_DIR}/{f.name}")
    return f"dmd-fitter-results-{datetime.now().strftime('%Y%m%d-%H%M')}.zip", buf.getvalue()


THUMB_WIDTH = 240


def thumb(st: State, path: str, b2s_table: str = "") -> Path:
    """The picture to show small for a media file, or for a table's .directb2s backglass."""
    tables = Path(st.a.tables)
    if b2s_table:
        folder = tables / b2s_table
        pic = media.b2s.backglass_picture(folder) if folder.parent == tables and folder.is_dir() else None
        if pic is None:
            raise ValueError("No backglass picture.")
        src = pic.resolve()
    else:
        src = mserve.resolve(path, media_roots(st))
    if mserve.kind(src) == "audio":
        raise ValueError("A sound has no picture.")
    ff = core.find_ffmpeg(st.a.ffmpeg, tables) if tables.is_dir() else core.find_ffmpeg(st.a.ffmpeg)
    if ff:
        try:
            return mserve.poster(src, ff, core.HERE / "dmd-fitter-preview" / POSTER_DIR, THUMB_WIDTH)
        except ValueError:
            pass
    if mserve.kind(src) == "image":
        return src
    raise ValueError("No picture of this video without ffmpeg.")


def _targets(raw: Any) -> list[tuple[str, str]]:
    out = []
    for t in list(raw or [])[:4]:
        if isinstance(t, dict) and t.get("side") in ("vpx", "popper") and str(t.get("key") or ""):
            out.append((str(t["side"]), str(t["key"])))
    return out


def browse_file(start: Path) -> str:
    """Windows' own Open dialog, starting in ``start``; the file chosen, or "" when cancelled."""
    if os.name != "nt":
        raise ValueError("Browse works on Windows only: drag the file onto the box instead.")
    script = ("Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.OpenFileDialog; "
              "$d.InitialDirectory = $env:SM_START; $d.Title = 'Choose the media file'; "
              "$d.Filter = 'Pictures, videos and sounds|*.png;*.jpg;*.jpeg;*.gif;*.webp;*.apng;*.bmp;*.mp4;*.m4v;*.webm;*.mov;*.mkv;*.avi;*.f4v;*.flv;*.wmv;*.mpg;*.mp3;*.ogg;*.wav;*.flac;*.m4a;*.wma|All files|*.*'; "
              "$f = New-Object System.Windows.Forms.Form; $f.TopMost = $true; "
              "if ($d.ShowDialog($f) -eq 'OK') { [Console]::OutputEncoding = [Text.Encoding]::UTF8; Write-Output $d.FileName }")
    res = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], capture_output=True, timeout=600,
                         env={**os.environ, "SM_START": str(start)}, creationflags=0x08000000, check=False)
    return res.stdout.decode("utf-8", errors="replace").strip()


POSTER_DIR = "media-poster"  # in the preview folder: still frames of videos the browser cannot play


def media_roots(st: State) -> list[Path]:
    """Where a preview may come from: the Tables folder, Popper's media folders, and the app's own picture folders."""
    tables = Path(st.a.tables)
    pop = media.Popper(media.find_popper(tables, getattr(st.a, "popper_dir", "") or ""))
    roots = [tables, core.HERE / "dmd-fitter-preview" / POSTER_DIR, media.b2s.CACHE] + pop.dirs
    if pop.root is not None:
        roots.append(pop.root / "POPMedia")
    return [r for r in roots if r.is_dir()]


def handle(st: State, path: str, body: dict[str, Any]) -> dict[str, Any]:
    """Every POST action; returns the JSON answer.  Raises ValueError for a message the page shows."""

    a = st.a
    if path == "/api/ping":
        st.last_ping = time.time()
        return {"ok": True}
    if path == "/api/state":
        with st.lock:
            return {"version": VERSION, "settings": st.settings(), "job": dict(st.job), "rows": [_row_out(r) for r in st.rows]}
    if path == "/api/pref":  # what was chosen on the page: filters, colors, open sections
        key, value = str(body.get("key") or ""), str(body.get("value") or "")
        if not re.fullmatch(r"[a-zA-Z0-9-]{1,40}", key) or len(value) > 20000:
            raise ValueError("Unknown setting.")
        with _save_lock:
            st.app["ui"] = {**(st.app.get("ui") or {}), key: value}
            save_app_settings(st.app)
        return {}
    if path == "/api/settings":
        _apply_settings(st, body)
        return {"settings": st.settings()}
    if path == "/api/scan":
        _apply_settings(st, body.get("settings") or {})
        with st.lock:
            if st.job["running"]:
                raise ValueError("A scan is already running.")
            st.job.update(running=True, n=0, total=0, table="", error="")
        only = [str(x) for x in (body.get("only") or []) if str(x).strip()]
        threading.Thread(target=_scan, args=(st, only, bool(body.get("new")), bool(body.get("cached_only"))), daemon=True).start()
        return {"ok": True}
    if path == "/api/export-save":
        # the ZIP written into the folder chosen under Folders and options (a browser always uses its own Downloads)
        sd = str(st.app.get("save_dir") or "").strip()
        folder = Path(sd)
        if not sd or not folder.is_dir():
            raise ValueError("Set the folder to save ZIPs to (under Folders and options) first, or leave it empty to download them.")
        names = body.get("tables")
        name, data = export_zip(st, [str(x) for x in names] if isinstance(names, list) else None)
        out = folder / name
        out.write_bytes(data)
        return {"path": str(out), "size": len(data)}
    if path in ("/api/nudge", "/api/table"):
        # one table's own settings: "adj" (each edge), "manual" (a box placed by hand, or null to go back to the
        # detected one), "method" (how to detect it: re-detects that table)
        name = str(body.get("table") or "")
        with st.lock:
            row = next((r for r in st.rows if r["table"] == name), None)
        if row is None:
            raise ValueError("Scan that table first.")
        ent = core._table_entry(a.table_settings.get(name))
        if "adj" in body:
            v = body["adj"]
            ent["adj"] = [int(x or 0) for x in v][:4] if isinstance(v, list) and len(v) == 4 else [0, 0, 0, 0]
        if "manual" in body:
            m = body["manual"]
            ent["manual"] = [max(0, int(x)) for x in m][:4] if isinstance(m, list) and len(m) == 4 and int(m[2]) > 0 and int(m[3]) > 0 else None
            if ent["manual"]:
                ent["use"] = ""  # a box placed by hand replaces "Use current setting"
        if "use" in body:
            ent["use"] = body["use"] if body["use"] in ("vpx", "popper") else ""
            if ent["use"]:
                ent["manual"], ent["adj"] = None, [0, 0, 0, 0]
        redetect = "method" in body and body["method"] in core.fm.METHODS and body["method"] != ent["method"]
        if "source" in body or "file" in body:  # another FullDMD media to measure: detect that table again
            src = body.get("source", ent["source"])
            src = src if src in ("medias", "pup", "b2s") else ""
            fil = str(body.get("file", ent["file"]) or "") if src == "pup" else ""
            if (src, fil) != (ent["source"], ent["file"]):
                ent["source"], ent["file"], redetect = src, fil, True
        if "method" in body and body["method"] in core.fm.METHODS:
            ent["method"] = body["method"]
        if "no_dmd" in body:
            ent["no_dmd"] = bool(body["no_dmd"])
            redetect = True  # either skip measuring it from now on, or measure it again
        if redetect:
            ent["manual"] = None  # a new detection replaces a box placed by hand
        a.table_settings[name] = ent
        core.save_table_settings(a.table_settings)
        if redetect or body.get("redetect"):
            tables = Path(a.tables)
            ff = core.find_ffmpeg(a.ffmpeg, tables)
            if not ff:
                raise ValueError("ffmpeg was not found.")
            new_rows = core.plan(tables, a, ff, core.HERE / "dmd-fitter-preview", None, core.read_dmddevice(core.find_dmddevice(a.dmddevice, tables)),
                                 core.dmd_origin(a.dmd_origin, tables), names=[name])
            if not new_rows:
                raise ValueError("That table folder is gone.")
            nr = new_rows[0]
            nr["rendered"] = list(nr["new"]) if nr.get("new") else None
            with st.lock:
                st.rows = [nr if r["table"] == name else r for r in st.rows]
            return {"row": _row_out(nr), "redetected": True}
        with st.lock:
            row["adj"], row["manual"], row["pick"], row["use"] = ent["adj"], ent["manual"], ent["method"], ent["use"]
            if not ent["use"] and not ent["manual"] and row.get("note", "").startswith(("keeps the current", "uses the 10.8", "placed by hand")):
                row["note"] = "back to the detected box"
            row["new"] = core.new_rect(row, a)
            core.settle(row, a)
            return {"row": _row_out(row)}
    if path in ("/api/apply", "/api/undo", "/api/launch"):
        names = [str(x) for x in (body.get("tables") or [])]
        if not names:
            raise ValueError("Tick at least one table first.")
        tables = Path(a.tables)
        if path == "/api/launch" and body.get("apply_first"):
            handle(st, "/api/apply", {"tables": names[:1]})
        if path == "/api/launch":
            folder = tables / names[0]
            if not folder.is_dir() or folder.parent != tables:
                raise ValueError("That table folder is not in the Tables folder.")
            why = core.launch_folder(tables, folder, a.vpx_root)
            if why:
                raise ValueError(why)
            return {"message": f"Started {names[0]} in VPX 10.9 (not through Popper)."}
        if ml.vpx_running():
            raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
        if path == "/api/undo":
            done: list[str] = []
            for n in names:
                done += core.undo(tables, [n]) if (tables / n).is_dir() else []
            return {"message": f"Put back {len(done)} file(s)." if done else "Nothing to put back.", "done": done}
        with st.lock:
            pick = [dict(r, do=True) for r in st.rows if r["table"] in set(names) and r.get("new")]
        if not pick:
            raise ValueError("None of the ticked tables has a new position (scan them first).")
        done = core.apply(pick, datetime.now().strftime("%Y%m%d-%H%M%S"))
        written = {d.split(": ", 1)[0] for d in done}
        with st.lock:
            for r in st.rows:
                if r["table"] in written:
                    r["vpx_now"], r["do"], r["note"] = list(r["new"]), False, "applied"
                    r["applied_at"], r["applied_match"] = datetime.now().strftime("%Y%m%d-%H%M%S"), True
        skipped = [r["table"] for r in pick if r["table"] not in written]
        return {"message": f"Applied {len(written)} table(s): {len(done)} file(s) written, each backed up first."
                + (f" Nothing written for {', '.join(skipped)}: no .vpx in the folder." if skipped else ""), "done": done}
    if path == "/api/popper":  # Popper's screens and what stays on during play, for the layout
        tables = Path(a.tables)
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        db = popper_app.Database(pinup, tables)
        name = str(body.get("table") or "")
        folder = tables / name if name else None
        if folder is not None and (folder.parent != tables or not folder.is_dir()):
            raise ValueError("Choose a table.")
        inis = screens.table_inis(folder) if folder else []
        entries = db.entries(inis[0].stem) if inis else []
        app_path = screens.global_ini(tables, a.vpx_root)
        origins = {}
        for s in (screens.screens(app_path, inis) if app_path else []):
            m = re.search(r"\[(-?\d+), (-?\d+)\]$", s["id"])
            if m:
                origins[s["id"]] = [int(m[1]), int(m[2])]
        first = next((e for e in entries if e["new"]), None)
        return {"screens": popper_app.screens(pinup), "origins": origins, "keep": first["keep"] if first else db.default_keep(),
                "tables": [{"emulator": e["emulator"], "new": e["new"], "own": e["own"],
                            "keep": [popper_app.NAMES.get(n, f"Screen {n}") for n in e["keep"]],
                            "warning": popper_app.wrong_settings(e["emu"], app_path, os.environ.get("APPDATA", "")) if app_path and e["new"] else ""} for e in entries]}
    if path == "/api/views":  # what each monitor shows in Popper's menu, VPX's table selector and during play
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        return fitter_views.views(tables, folder, a.vpx_root, media.find_popper(tables, getattr(a, "popper_dir", "") or ""))
    if path == "/api/last-run":
        tables = Path(a.tables)
        app_path = screens.global_ini(tables, a.vpx_root)
        log = app_path.parent / "vpinball.log" if app_path else None
        return {"log": str(log or ""), "run": lastrun.last_run(lastrun.read_log(log), str(body.get("table") or "")) if log else None}
    if path in ("/api/tables", "/api/tables-one", "/api/tables-fine"):  # Inspect
        tables = Path(a.tables)
        if not tables.is_dir():
            raise ValueError("Set the Tables folder first.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        marks = st.app.setdefault("fine", {})

        def save() -> None:
            try:
                (core.HERE / TABLES_STATUS).write_text(json.dumps({"rows": st.tables["rows"], "when": st.tables["when"], "version": VERSION}), encoding="utf-8")
            except OSError:
                pass

        def one(name: str) -> None:
            got = alltables.check(tables, a.vpx_root, pinup, marks, only=name)
            with st.lock:
                rows = [r for r in st.tables["rows"] if r["table"] != name] + got
                st.tables["rows"] = sorted(rows, key=lambda r: r["table"].casefold())
            save()

        if path == "/api/tables-fine":
            name, ident = str(body.get("table") or ""), str(body.get("id") or "")
            keep = [i for i in marks.get(name, []) if i != ident] + ([ident] if body.get("fine") else [])
            if keep:
                marks[name] = keep
            else:
                marks.pop(name, None)
            save_app_settings(st.app)
            one(name)
        elif path == "/api/tables-one":
            one(str(body.get("table") or ""))
        elif body.get("start") and not st.tables["running"]:
            def work() -> None:
                def progress(n: int, total: int, name: str) -> None:
                    with st.lock:
                        st.tables.update(n=n, total=total, table=name)
                try:
                    rows = alltables.check(tables, a.vpx_root, pinup, marks, progress=progress)
                    with st.lock:
                        st.tables.update(rows=rows, when=datetime.now().strftime("%Y-%m-%d %H:%M"), error="")
                    save()
                except Exception as exc:  # noqa: BLE001 - shown on the page
                    with st.lock:
                        st.tables["error"] = f"{type(exc).__name__}: {exc}"
                finally:
                    with st.lock:
                        st.tables["running"] = False
            with st.lock:
                st.tables.update(running=True, n=0, total=0, table="", error="")
            threading.Thread(target=work, daemon=True).start()
        with st.lock:
            return {**st.tables, "kinds": alltables.KINDS}
    if path == "/api/media-poster":  # a still frame of a video the browser cannot play
        src = mserve.resolve(str(body.get("path") or ""), media_roots(st))
        if mserve.kind(src) == "image":
            return {"path": str(src)}
        if mserve.kind(src) == "audio":
            raise ValueError("A sound file has no picture.")
        ff = core.find_ffmpeg(a.ffmpeg, Path(a.tables)) if Path(a.tables).is_dir() else core.find_ffmpeg(a.ffmpeg)
        return {"path": str(mserve.poster(src, ff, core.HERE / "dmd-fitter-preview" / POSTER_DIR))}
    if path in ("/api/guide", "/api/guide-one", "/api/guide-fine", "/api/guide-fix"):  # the Guide: what one front end lacks, one table at a time
        tables = Path(a.tables)
        if not tables.is_dir():
            raise ValueError("Set the Tables folder first.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        marks = st.app.setdefault("guide_fine", {})

        def save_guide() -> None:
            try:
                (core.HERE / GUIDE_STATUS).write_text(json.dumps({"rows": st.guide["rows"], "when": st.guide["when"], "version": VERSION}), encoding="utf-8")
            except OSError:
                pass

        def recheck(names: list[str]) -> list[dict[str, Any]]:
            got = guide.check(tables, a.vpx_root, pinup, marks, only=names)
            with st.lock:
                st.guide["rows"] = sorted([r for r in st.guide["rows"] if r["table"] not in names] + got, key=lambda r: r["table"].casefold())
            save_guide()
            return got

        def table_name(text: Any) -> str:
            name = str(text or "")
            if not name or (tables / name).parent != tables or not (tables / name).is_dir():
                raise ValueError("Choose a table.")
            return name

        if path == "/api/guide-one":
            return {"rows": recheck([table_name(body.get("table"))])}
        if path == "/api/guide-fine":
            name, ident = table_name(body.get("table")), str(body.get("id") or "")
            keep = [i for i in marks.get(name, []) if i != ident] + ([ident] if body.get("fine") else [])
            if keep:
                marks[name] = keep
            else:
                marks.pop(name, None)
            save_app_settings(st.app)
            return {"rows": recheck([name])}
        if path == "/api/guide-fix":  # the copies the guide offers: {items: [{table, fix: {action: "copy", to, type, source}}]}
            popper = media.Popper(pinup)
            made, touched, problems = 0, [], []
            for item in list(body.get("items") or [])[:2000]:
                name, fix = table_name(item.get("table")), item.get("fix") or {}
                folder = tables / name
                if fix.get("action") == "priority":
                    try:
                        loop.raise_priority(tables, folder, str(fix.get("window") or ""), a.vpx_root)
                        made += 1
                        if name not in touched:
                            touched.append(name)
                    except ValueError as exc:
                        problems.append(f"{name}: {exc}")
                    continue
                if fix.get("action") != "copy" or fix.get("to") not in ("vpx", "popper"):
                    continue
                typ = str(fix.get("type") or "")
                try:
                    if fix["to"] == "popper":
                        names = media.copy_to_popper(folder, popper, [typ])
                    elif fix.get("source") == "b2s":
                        pic = media.b2s.backglass_picture(folder)
                        if pic is None:
                            raise ValueError("The .directb2s has no backglass picture.")
                        names = [media.copy_one(folder, popper, pic, "vpx", "Backglass").name]
                    else:
                        names = media.copy(folder, popper, [typ])
                except ValueError as exc:
                    problems.append(f"{name}: {exc}")
                    continue
                if names:
                    made += len(names)
                    if name not in touched:
                        touched.append(name)
            if touched:
                fresh = media.grid([tables / n for n in touched], media.Popper(pinup))
                with st.lock:
                    st.media["rows"] = sorted([r for r in st.media["rows"] if r["table"] not in touched] + fresh, key=lambda r: r["table"].casefold())
                try:
                    (core.HERE / MEDIA_STATUS).write_text(json.dumps({"rows": st.media["rows"], "when": st.media["when"], "version": VERSION}), encoding="utf-8")
                except OSError:
                    pass
            message = (f"Fixed {made} item(s) for {len(touched)} table(s)." if made else "Nothing was changed.") + (f" {problems[0]}" if problems else "")
            return {"message": message, "rows": recheck(touched) if touched else [], "touched": touched}
        if body.get("start") and not st.guide["running"]:
            def work_guide() -> None:
                def progress(n: int, total: int, name: str) -> None:
                    with st.lock:
                        st.guide.update(n=n, total=total, table=name)
                try:
                    rows = guide.check(tables, a.vpx_root, pinup, marks, progress=progress)
                    with st.lock:
                        st.guide.update(rows=rows, when=datetime.now().strftime("%Y-%m-%d %H:%M"), error="")
                    save_guide()
                except Exception as exc:  # noqa: BLE001 - shown on the page
                    with st.lock:
                        st.guide["error"] = f"{type(exc).__name__}: {exc}"
                finally:
                    with st.lock:
                        st.guide["running"] = False
            with st.lock:
                st.guide.update(running=True, n=0, total=0, table="", error="")
            threading.Thread(target=work_guide, daemon=True).start()
        with st.lock:
            return {**st.guide, "popper_ok": bool(pinup), "popper": str(pinup or "")}
    if path in ("/api/media-browse", "/api/media-place"):  # Blank screens: a file picked in Windows' own dialog, saved as a screen's media
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        if path == "/api/media-browse":
            start = media._child(folder, "medias") or folder / "medias"
            start.mkdir(exist_ok=True)
            return {"path": browse_file(start)}
        src = Path(str(body.get("path") or ""))
        if not src.is_file():
            raise ValueError("That file is not there any more.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        made = media.place(folder, media.Popper(pinup), src, _targets(body.get("targets")), bool(body.get("replace")), bool(body.get("add")))
        return {"message": "Saved as " + ", ".join(f"{p.parent.name}\\{p.name}" for p in made) + "."}
    if path in ("/api/media-table", "/api/media-plan", "/api/media-copy2", "/api/media-open"):  # the Media Editor: one table, both sides
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        popper = media.Popper(pinup)
        out: dict[str, Any] = {"message": ""}
        if path == "/api/media-plan":  # what each copy would do, before it is done
            known = media.sources(folder, popper)
            plans = {}
            for item in list(body.get("items") or [])[:200]:
                src = known.get(str(item.get("file") or ""))
                plan = media.plan_copy(folder, popper, src, str(item.get("to_side") or ""), str(item.get("to_key") or "")) if src else \
                    {"ok": False, "error": "Choose a file.", "dest": None, "old": None}
                plans[str(item.get("id") or "")] = {"ok": plan["ok"], "error": plan["error"], "dest": plan["dest"].name if plan["dest"] else "",
                                                    "exists": plan["old"] is not None, "extra": plan["extra"].name if plan.get("extra") else ""}
            return {"plans": plans}
        if path == "/api/media-copy2":
            src = media.sources(folder, popper).get(str(body.get("file") or ""))
            if src is None:
                raise ValueError("Choose a file.")
            dest = media.copy_one(folder, popper, src, str(body.get("to_side") or ""), str(body.get("to_key") or ""), bool(body.get("replace")), bool(body.get("add")))
            out["message"] = f"Copied to {dest.parent.name}\\{dest.name}."
            popper = media.Popper(pinup)  # Popper's folders are read once: read them again after the copy
        elif path == "/api/media-open":
            side, key = str(body.get("side") or ""), str(body.get("key") or "")
            where = Path(media.detail(folder, popper)["medias_dir"]) if side == "vpx" else media.popper_target(folder, popper, key)["dir"]
            if where is None or not where.is_dir():
                raise ValueError("That folder does not exist yet.")
            if os.name != "nt":
                raise ValueError(f"Open folder works on Windows only. The folder is {where}")
            os.startfile(str(where))  # type: ignore[attr-defined]  # noqa: S606
            return {"message": f"Opened {where}"}
        out.update(media.detail(folder, popper))
        return out
    if path == "/api/media-bulk":  # copy what one side lacks, for several tables: {items: [{table, types}], to: "vpx" | "popper"}
        tables = Path(a.tables)
        if not tables.is_dir():
            raise ValueError("Set the Tables folder first.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")
        to = str(body.get("to") or "")
        if to not in ("vpx", "popper"):
            raise ValueError("Choose where to copy to.")
        popper = media.Popper(pinup)
        made, touched, skipped = 0, [], []
        for item in list(body.get("items") or [])[:2000]:
            folder = tables / str(item.get("table") or "")
            if folder.parent != tables or not folder.is_dir():
                raise ValueError("Choose a table.")
            types = [str(t) for t in item.get("types") or []]
            try:
                names = media.copy(folder, popper, types) if to == "vpx" else media.copy_to_popper(folder, popper, types)
            except ValueError as exc:
                skipped.append(f"{folder.name}: {exc}")
                continue
            if names:
                made += len(names)
                touched.append(folder.name)
        if touched:
            got = media.grid([tables / n for n in touched], media.Popper(pinup))
            with st.lock:
                st.media["rows"] = sorted([r for r in st.media["rows"] if r["table"] not in touched] + got, key=lambda r: r["table"].casefold())
            try:
                (core.HERE / MEDIA_STATUS).write_text(json.dumps({"rows": st.media["rows"], "when": st.media["when"], "version": VERSION}), encoding="utf-8")
            except OSError:
                pass
        where = "into Popper" if to == "popper" else "into medias"
        message = (f"Copied {made} file(s) {where} for {len(touched)} table(s)." if made else "Nothing to copy.") \
            + (f" Skipped {len(skipped)}: {skipped[0]}" if skipped else "")
        with st.lock:
            return {**st.media, "popper": str(pinup or ""), "columns": media.columns(), "message": message, "touched": touched}
    if path in ("/api/media-grid", "/api/media-grid-one"):  # the Media tab: every table's media on both sides
        tables = Path(a.tables)
        if not tables.is_dir():
            raise ValueError("Set the Tables folder first.")
        pinup = media.find_popper(tables, getattr(a, "popper_dir", "") or "")

        def save_media() -> None:
            try:
                (core.HERE / MEDIA_STATUS).write_text(json.dumps({"rows": st.media["rows"], "when": st.media["when"], "version": VERSION}), encoding="utf-8")
            except OSError:
                pass

        def folders(only: str = "") -> list[Path]:
            return [p for p in core.table_folders(tables, []) if any(p.glob("*.vpx")) and (not only or p.name == only)]

        if path == "/api/media-grid-one":
            name = str(body.get("table") or "")
            got = media.grid(folders(name), media.Popper(pinup))
            with st.lock:
                st.media["rows"] = sorted([r for r in st.media["rows"] if r["table"] != name] + got, key=lambda r: r["table"].casefold())
            save_media()
        elif body.get("start") and not st.media["running"]:
            def work_media() -> None:
                def progress(n: int, total: int, name: str) -> None:
                    with st.lock:
                        st.media.update(n=n, total=total, table=name)
                try:
                    rows = media.grid(folders(), media.Popper(pinup), progress)
                    with st.lock:
                        st.media.update(rows=rows, when=datetime.now().strftime("%Y-%m-%d %H:%M"), error="")
                    save_media()
                except Exception as exc:  # noqa: BLE001 - shown on the page
                    with st.lock:
                        st.media["error"] = f"{type(exc).__name__}: {exc}"
                finally:
                    with st.lock:
                        st.media["running"] = False
            with st.lock:
                st.media.update(running=True, n=0, total=0, table="", error="")
            threading.Thread(target=work_media, daemon=True).start()
        with st.lock:
            return {**st.media, "popper": str(pinup or ""), "columns": media.columns()}
    if path in ("/api/loop", "/api/loop-apply"):  # what MediaLoop plays on each window of one table, and how
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        message = ""
        if path == "/api/loop-apply":
            want = body.get("want") if isinstance(body.get("want"), dict) else {}
            message = loop.apply(tables, folder, want, a.vpx_root)
        popper = media.Popper(media.find_popper(tables, getattr(a, "popper_dir", "") or ""))
        return {"message": message, "loop": loop.read(tables, folder, a.vpx_root, popper)}
    if path == "/api/loop-overview":  # every table: where MediaLoop plays, and where it could
        tables = Path(a.tables)
        if not tables.is_dir():
            raise ValueError("Set the Tables folder first.")
        return loop.overview(tables, a.vpx_root, media.Popper(media.find_popper(tables, getattr(a, "popper_dir", "") or "")))
    if path == "/api/loop-preview":  # the files a pattern gives, in MediaLoop's order, before it is saved
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        files = loop.resolve(str(body.get("pattern") or ""), folder)[:500]
        return {"files": [{"value": loop.written(f, folder), "name": f.name, "kind": "video" if f.suffix.casefold() in loop.VIDEOS else "picture"}
                          for f in files]}
    if path == "/api/normal-apply":
        message = screens.apply_normal(Path(a.tables), {str(k): str(v or "") for k, v in (body.get("want") or {}).items()}, a.vpx_root)
        return {"message": message, "state": screens.normal_state(Path(a.tables), a.vpx_root)}
    if path == "/api/normal-undo":
        message = screens.undo_normal(Path(a.tables), a.vpx_root)
        return {"message": message, "state": screens.normal_state(Path(a.tables), a.vpx_root)}
    if path == "/api/health":
        return {"issues": health.check(Path(a.tables), a.vpx_root, str(body.get("table") or ""), media.find_popper(Path(a.tables), getattr(a, "popper_dir", "") or "")), "kinds": health.KINDS}
    if path == "/api/health-fix":
        tables = Path(a.tables)
        done, failed = [], []
        for item in list(body.get("items") or [])[:1000]:
            folder = tables / str(item.get("table") or "")
            if folder.parent != tables or not folder.is_dir():
                raise ValueError("Choose a table.")
            done.append(health.fix(tables, folder, str(item.get("fix") or ""), a.vpx_root))
            with st.lock:  # measured rows of this table are converted differently now
                st.rows = [r for r in st.rows if r["table"] != folder.name]
        if not done:
            raise ValueError("Nothing to fix.")
        return {"message": " ".join(done) if len(done) < 4 else f"Fixed {len(done)} item(s)."}
    if path == "/api/changes":
        return {"changes": health.changes(Path(a.tables))}
    if path == "/api/start":  # what happens when the page opens: off the internet unless checks at start are on
        auto, st.auto_update = st.auto_update, False
        return {"auto": auto, "medialoop": ml.status(Path(st.a.tables), st.a.vpx_root, online=False)}
    if path == "/api/app-update":  # "Check for app update": install a newer version and restart into it
        info = upd.check(VERSION)
        out = {"status": info["status"], "restart": False, "message": info["text"], "medialoop": ml.status(Path(st.a.tables), st.a.vpx_root)}
        if info["status"] != "newer":
            return out
        with st.lock:
            if st.job["running"]:
                raise ValueError("A scan is running: check for the update when it is done.")
        upd.stage(upd.download(info, core.HERE / "_update"), core.HERE)
        if os.name != "nt" or not (core.HERE / "run_screen_manager.bat").is_file():
            return {**out, "message": f"Downloaded {info['latest']}: it installs the next time you start run_screen_manager.bat."}
        st.restart = str(info["latest"])
        st.stop.set()
        return {**out, "restart": True, "message": f"Installing {info['latest']}. It restarts by itself; this page reloads."}
    if path == "/api/medialoop-update":
        return {"message": ml.update(Path(st.a.tables), st.a.vpx_root), "medialoop": ml.status(Path(st.a.tables), st.a.vpx_root)}
    if path in ("/api/screens", "/api/screens-apply", "/api/screens-reset", "/api/screens-undo", "/api/whole"):
        tables = Path(a.tables)
        name = str(body.get("table") or "")
        if path == "/api/screens" and not name:
            if not tables.is_dir():
                raise ValueError("Set the Tables folder first.")
            return {"tables": [p.name for p in core.table_folders(tables, []) if any(p.glob("*.vpx"))], "state": screens.normal_state(tables, a.vpx_root)}
        folder = tables / name
        if not name or folder.parent != tables or not folder.is_dir():
            raise ValueError("Choose a table.")
        message = ""
        if path == "/api/screens-undo":
            if ml.vpx_running():
                raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
            message = ini_file.undo(folder, core.pup_rect, core.set_pup_rect)
            with st.lock:
                st.rows = [r for r in st.rows if r["table"] != name]
        elif path == "/api/whole":
            message = screens.fix_window(tables, folder, a.vpx_root)
            with st.lock:
                for r in st.rows:
                    if r["table"] == name:
                        r["window"] = ""
            return {"message": message}
        elif path != "/api/screens":
            want = None if path == "/api/screens-reset" else {str(k): str(v or "") for k, v in (body.get("want") or {}).items()}
            message = screens.apply(tables, folder, want, core.set_pup_rect, core.pup_displays(folder), a.vpx_root)
            with st.lock:  # measured rows of this table are converted differently now
                st.rows = [r for r in st.rows if r["table"] != name]
        return {"message": message, "state": {**screens.state(tables, folder, a.vpx_root), "media": core.window_media(folder)}}
    if path == "/api/medialoop-setup":
        return {"message": ml.setup(Path(st.a.tables), st.a.vpx_root), "medialoop": ml.status(Path(st.a.tables), st.a.vpx_root)}
    if path == "/api/quit":
        st.stop.set()
        return {"ok": True}
    raise ValueError(f"Unknown action {path}.")


UPLOAD_MAX = 4 * 1024 ** 3  # a dropped file may be a long video, but not more than this


def upload(st: State, req: BaseHTTPRequestHandler) -> dict[str, Any]:
    """Save a dropped file (the request body) into the table's backup folder, then as the screen's media; the copy is removed after."""
    from urllib.parse import parse_qs

    q = parse_qs(urlparse(req.path).query)
    tables = Path(st.a.tables)
    name = (q.get("table") or [""])[0]
    folder = tables / name
    if not name or folder.parent != tables or not folder.is_dir():
        raise ValueError("Choose a table.")
    fname = Path((q.get("name") or [""])[0]).name
    if not fname or media._extensions("Backglass").isdisjoint({Path(fname).suffix.casefold()}) and Path(fname).suffix.casefold() not in media.AUDIO:
        raise ValueError("Drop a picture, a video or a sound file.")
    size = int(req.headers.get("Content-Length") or 0)
    if size <= 0 or size > UPLOAD_MAX:
        raise ValueError("That file is empty or too large.")
    try:
        targets = _targets(json.loads((q.get("targets") or ["[]"])[0]))
    except ValueError:
        targets = []
    tmp_dir = folder / ini_file.BACKUP_DIR / "dropped"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp = tmp_dir / fname
    left = size
    with tmp.open("wb") as f:
        while left > 0:
            chunk = req.rfile.read(min(1024 * 1024, left))
            if not chunk:
                break
            f.write(chunk)
            left -= len(chunk)
    try:
        if left:
            raise ValueError("The file did not arrive whole: try again.")
        pinup = media.find_popper(tables, getattr(st.a, "popper_dir", "") or "")
        made = media.place(folder, media.Popper(pinup), tmp, targets, (q.get("replace") or [""])[0] == "1", (q.get("add") or [""])[0] == "1")
    finally:
        tmp.unlink(missing_ok=True)
    return {"message": "Saved as " + ", ".join(f"{p.parent.name}\\{p.name}" for p in made) + "."}


def make_handler(st: State, page: str) -> type[BaseHTTPRequestHandler]:
    prev_dir = core.HERE / "dmd-fitter-preview"

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:  # quiet
            return

        def _send(self, code: int, data: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            u = urlparse(self.path)
            if u.path == "/":
                self._send(200, page.replace("__TOKEN__", st.token).replace("__LOGO__", LOGO_PNG_B64).replace("__OVS__", OVS_HTML).replace("__VERSION__", VERSION).replace("__PREFS__", json.dumps(st.app.get("ui") or {}).replace("<", "\\u003c")).encode("utf-8"), "text/html; charset=utf-8")
                return
            if u.path == "/api/export.zip":
                from urllib.parse import parse_qs

                if not secrets.compare_digest((parse_qs(u.query).get("t") or [""])[0], st.token):
                    self._send(403, b"bad token", "text/plain")
                    return
                only = parse_qs(u.query).get("tables")
                names = None
                if only:
                    try:
                        names = [str(x) for x in json.loads(only[0])]
                    except ValueError:
                        names = None
                name, data = export_zip(st, names)
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if u.path == "/thumb":  # a small picture of a media file (ffmpeg), or the picture itself when there is no ffmpeg
                from urllib.parse import parse_qs

                q = parse_qs(u.query)
                if not secrets.compare_digest((q.get("t") or [""])[0], st.token):
                    self._send(403, b"bad token", "text/plain")
                    return
                try:
                    out = thumb(st, (q.get("p") or [""])[0], (q.get("b2s") or [""])[0])
                    self._send(200, out.read_bytes(), mserve.TYPES.get(out.suffix.casefold(), "application/octet-stream"))
                except (ValueError, OSError):
                    self._send(404, b"not found", "text/plain")
                return
            if u.path == "/media":  # a media file for a preview, with Range so a video can seek
                from urllib.parse import parse_qs

                q = parse_qs(u.query)
                if not secrets.compare_digest((q.get("t") or [""])[0], st.token):
                    self._send(403, b"bad token", "text/plain")
                    return
                try:
                    f = mserve.resolve((q.get("p") or [""])[0], media_roots(st))
                except ValueError:
                    self._send(404, b"not found", "text/plain")
                    return
                size = f.stat().st_size
                rng = mserve.parse_range(self.headers.get("Range", ""), size)
                if rng == "bad":
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                first, last = rng if isinstance(rng, tuple) else (0, size - 1)
                self.send_response(206 if isinstance(rng, tuple) else 200)
                self.send_header("Content-Type", mserve.TYPES.get(f.suffix.casefold(), "application/octet-stream"))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(max(0, last - first + 1)))
                if isinstance(rng, tuple):
                    self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                try:
                    for data in mserve.chunks(f, first, last):
                        self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass  # the page stopped the video or moved on
                return
            if u.path.startswith("/preview/"):
                name = unquote(u.path[len("/preview/"):])
                sub = prev_dir
                if name.startswith(core.BASE_DIR + "/"):
                    sub, name = prev_dir / core.BASE_DIR, name[len(core.BASE_DIR) + 1:]
                f = sub / name
                if "/" in name or "\\" in name or ".." in name or not name.endswith(".png") or not f.is_file():
                    self._send(404, b"not found", "text/plain")
                    return
                self._send(200, f.read_bytes(), "image/png")
                return
            self._send(404, b"not found", "text/plain")

        def do_POST(self) -> None:  # noqa: N802
            if not secrets.compare_digest(self.headers.get("X-Token", ""), st.token):
                self._send(403, b'{"error": "bad token"}', "application/json")
                return
            if urlparse(self.path).path == "/api/media-upload":  # a file dropped on a blank screen: the bytes, then where it goes
                try:
                    out = upload(st, self)
                    self._send(200, json.dumps(out).encode("utf-8"), "application/json")
                except ValueError as exc:
                    self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"), "application/json")
                except Exception as exc:  # noqa: BLE001
                    self._send(500, json.dumps({"error": f"{type(exc).__name__}: {exc}"}).encode("utf-8"), "application/json")
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}") if n else {}
                out = handle(st, urlparse(self.path).path, body if isinstance(body, dict) else {})
                self._send(200, json.dumps(out).encode("utf-8"), "application/json")
            except ValueError as exc:
                self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"), "application/json")
            except Exception as exc:  # noqa: BLE001
                self._send(500, json.dumps({"error": f"{type(exc).__name__}: {exc}"}).encode("utf-8"), "application/json")

    return H


def _restart(port: int, version: str = "") -> None:
    """The VPX Migration Wizard's way: a helper in its own console window waits for this app and the window running
    run_screen_manager.bat to close, installs the staged update and starts run_screen_manager.bat again on the same port."""

    # the cmd.exe running run_screen_manager.bat, when the app has a window; without one (pythonw) that window is already gone
    console = os.getppid() if os.name == "nt" and not core.HIDDEN else 0
    upd.launch_helper(upd.helper_script(core.HERE, os.getpid(), ["--ui", "--no-browser", "--port", str(port)], console, version))


def serve(a: argparse.Namespace) -> int:
    st = State(a)
    # not after a restart for an update (--no-browser): a copy that failed to install would restart for ever
    st.auto_update = bool(st.app.get("check_at_start")) and not getattr(a, "no_browser", False)
    httpd = ThreadingHTTPServer(("127.0.0.1", int(getattr(a, "port", 0) or 0)), make_handler(st, PAGE))
    port = httpd.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"VPX Screen Manager {VERSION}: {url}\nClose the browser page to stop it (or press Ctrl+C here).", flush=True)
    if not getattr(a, "no_browser", False):
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()
    try:
        while not st.stop.wait(2):
            with st.lock:
                busy = st.job["running"]
            if not busy and time.time() - st.last_ping > IDLE_STOP:
                print("The page was closed: stopping.", flush=True)
                break
    except KeyboardInterrupt:
        pass
    httpd.shutdown()
    if st.restart:
        _restart(port, str(st.restart))
    return 0


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VPX Screen Manager</title>
<style>
:root{--c-new:#ff2a2a;--c-popper:#2878ff;--c-vpx:#be3cff;--c-box:#00c800;--c-frame:#ff8c00;color-scheme:dark;--bg:#0f131a;--card:#171d27;--card2:#1c2330;--border:#344158;--fg:#f0f4f8;--muted:#9aa6b8;--accent:#4aa3ff;--ok:#56d364;--warn:#f0c14b;--err:#ff6b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 'Segoe UI',system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 20px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
header h1{font-size:22px;font-weight:700;margin:0;white-space:nowrap}.brand{display:flex;align-items:center;gap:10px;flex:1}.brand .logo{display:block;width:40px;height:40px}
header button{background:#252f40;border-radius:6px;padding:4px 10px;font-size:13px}
#ver{font-size:13px;color:var(--muted);white-space:nowrap;margin-left:-4px}
#bar{display:flex;gap:6px;overflow-x:auto;padding:4px 18px;max-width:1400px;margin:0 auto}
.stepbtn{flex:1 1 170px;max-width:230px;text-align:left;padding:7px 9px;border-radius:10px;background:var(--card);border:2px solid var(--border);display:flex;flex-direction:column;gap:2px}
.stepbtn.on{background:#1d2a3f;box-shadow:0 0 0 2px var(--accent)}.stepbtn .t{font-weight:600;font-size:14px}.stepbtn .n{color:var(--muted);font-size:12px}.stepbtn .n.warn{color:var(--warn)}
#sw-map{display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap;margin:8px 0}
#sw-map .col{display:flex;flex-direction:column;gap:5px;min-width:0;max-width:460px}#sw-map select{width:100%}
.scr{border:2px solid var(--accent);border-radius:6px;background:#0f131a;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:4px;min-width:0;overflow:hidden}
.scr.none{border-color:var(--border);border-style:dashed}
.swrow{display:grid;gap:4px;padding:10px 0;border-bottom:1px solid var(--border)}.swrow select{max-width:320px}
#sw-table.empty{border:2px solid var(--accent);box-shadow:0 0 0 3px rgba(108,182,255,.25)}#sw-table.empty::placeholder{color:var(--muted)}
button.clear{padding:4px 9px;margin-left:4px;border-radius:50%;line-height:1}
.pill.on{background:#1f6feb;border-color:#1f6feb;color:#fff}#at-status,#at-kinds{gap:6px}
.tag.at-problem{background:#c93c37;color:#fff}.tag.at-review{background:#9a6700;color:#fff}.tag.at-healthy{background:#1a7f37;color:#fff}
.tag.kind-screens{background:#1f4f8f;color:#fff;border-color:#1f4f8f}.tag.kind-medialoop{background:#6e40c9;color:#fff;border-color:#6e40c9}.tag.kind-medias{background:#0e7a6e;color:#fff;border-color:#0e7a6e}
.at-item{display:flex;flex-wrap:wrap;align-items:center;gap:6px}.at-item button.small{padding:2px 10px;font-size:12.5px}.at-text{flex:1;min-width:280px}
.at-row td{vertical-align:middle}.at-detail td{background:#151b25}.at-item{padding:3px 0}.at-item.fine{opacity:.55}.at-views{border-collapse:collapse;margin:4px 0}.at-views th,.at-views td{position:static;border:1px solid var(--border);padding:4px 6px;text-align:left;vertical-align:top;font-size:12px}
.gu-fe{display:flex;flex-wrap:wrap;gap:12px;margin:10px 0}.gu-pick{flex:1 1 300px;text-align:left;padding:12px 14px;border-radius:10px;background:var(--card2);border:2px solid var(--border);display:flex;flex-direction:column;gap:4px}
.gu-pick.on{border-color:var(--accent);background:#1d2a3f}.gu-pick span{color:var(--muted);font-size:13px;font-weight:400}.gu-rec{border-left:3px solid var(--ok);padding:6px 12px;margin:8px 0;background:var(--card2);border-radius:4px}
.gu-nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}.gu-table{border:1px solid var(--border);border-radius:8px;padding:6px 14px 10px;background:var(--card2)}.gu-table h3{margin:8px 0 4px}
.gu-item{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;padding:7px 0;border-bottom:1px solid var(--border)}.gu-item.fine{opacity:.5}.gu-item .at-text{flex:1 1 320px}
.tag.gu-default{color:var(--warn);border-color:var(--warn)}.tag.gu-none{color:var(--err);border-color:var(--err)}.gu-done{color:var(--ok);font-weight:600;padding:8px 0}.gu-todo{width:auto}.gu-todo td{padding:3px 14px 3px 0;font-size:13px}
#me-grid th,#me-grid td{vertical-align:middle}#me-grid tr.me-row.open th,#me-grid tr.me-row.open td{background:#1d2a3f}#me-grid .me-edit-row>td{padding:8px;background:#151b25}
.gu-cell{margin-top:4px;display:flex;flex-wrap:wrap;gap:4px}.gu-cell button.small{padding:2px 9px;font-size:12px}.at-views tr.gu-other th,.at-views tr.gu-other td{opacity:.75}
#bl-table{border-collapse:collapse;width:100%}#bl-table th,#bl-table td{position:static;border:1px solid var(--border);padding:4px 6px;font-size:12.5px;vertical-align:top;text-align:left}
#bl-table thead th{background:var(--card2)}#bl-table .bl-name{white-space:nowrap}#bl-table td.bl-bad{background:rgba(255,107,107,.12)}
.bl-it{display:block;padding:1px 3px;border-radius:4px;overflow-wrap:anywhere}.bl-it.bad{cursor:pointer;color:var(--err);font-weight:600}.bl-it.def{cursor:pointer;color:var(--warn);font-weight:600}
.bl-it.bad:hover,.bl-it.def:hover{background:#1d2a3f}.bl-it.sel{outline:2px solid var(--accent)}.bl-fix td{background:#151b25!important}
.bl-drop{border:2px dashed var(--border);border-radius:8px;padding:14px;text-align:center;color:var(--muted);min-width:260px}.bl-drop.over{border-color:var(--accent);color:var(--fg)}
.bl-prev img,.bl-prev video{width:auto;height:auto;max-width:320px;max-height:180px;display:block;margin:6px 0;border-radius:4px;background:#000}
details.sec>summary{cursor:pointer;list-style:none}details.sec>summary::-webkit-details-marker{display:none}details.sec>summary h2{display:inline}details.sec>summary::before{content:"\25B8  ";color:var(--muted)}details.sec[open]>summary::before{content:"\25BE  "}
.dot{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:middle}.dot.problem{background:#e5534b}.dot.review{background:#e3b341}.dot.healthy{background:#3fb950}
.tag.c-problem{color:var(--err);border-color:var(--err);background:var(--bg)}.tag.c-missing{color:var(--warn);border-color:var(--warn);background:var(--bg)}
.me-dirs{display:flex;flex-direction:column;gap:14px;justify-content:center;align-items:stretch;min-width:230px;max-width:280px}.me-dirs .me-foot{flex-direction:column;align-items:stretch;border:1px solid var(--border);border-radius:8px;padding:8px;margin:0}
.me-dirs .me-foot select{max-width:none;width:100%}.me-three{display:grid;grid-template-columns:1fr auto 1fr;gap:12px;align-items:start}@media(max-width:1000px){.me-three{grid-template-columns:1fr}}
.me-dropz{border:2px dashed var(--border);border-radius:8px;padding:8px;text-align:center;color:var(--muted);margin-top:8px;font-size:12.5px}.me-dropz.over{border-color:var(--accent);color:var(--fg)}
#fx,#dz{position:fixed;inset:0;background:rgba(0,0,0,.6);display:none;align-items:center;justify-content:center;z-index:50}#fx .box,#dz .box{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:16px 18px;max-width:900px;width:92%;max-height:85vh;overflow:auto}
#fx-list label{display:flex;gap:8px;align-items:flex-start;padding:4px 0;border-bottom:1px solid var(--border);font-size:13px}
.me-dirs:empty{min-width:0}.me-dirs .me-foot{align-items:center;text-align:center}.me-arrow{font-size:34px;line-height:1;padding:4px 26px;font-weight:700}.me-eye{color:var(--accent);margin-left:8px}#me-grid td.me-cell.over{outline:2px dashed var(--accent);outline-offset:-3px;background:#1d2a3f}
#jobbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;max-width:1364px;margin:6px auto 0;padding:10px 14px;border-radius:8px;background:var(--card);border:2px solid var(--warn);position:sticky;top:61px;z-index:6;box-sizing:border-box;width:calc(100% - 36px)}
#jobbar progress{flex:1;min-width:160px}#jobbar:empty{display:none}.spin{width:14px;height:14px;border:2px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
#mg-table th.mg-first,#mg-table td.mg-first{position:sticky;left:0;top:auto;width:1%;z-index:1;background:var(--card);text-align:left;white-space:nowrap}#mg-table td.mg-first button{margin-left:8px}
#mg-table td.mm{cursor:pointer;white-space:nowrap}#mg-table td.mm:hover{outline:2px solid var(--accent);outline-offset:-2px}.mm-ok{color:var(--ok);font-weight:700}.mm-copy{color:var(--warn)}.mm-blank{color:var(--err)}.mm-side{display:block;font-size:11.5px;color:var(--muted)}
.bl-grid{border-collapse:collapse;width:100%}.bl-grid th,.bl-grid td{position:static;border:1px solid var(--border);padding:4px 6px;font-size:12.5px;vertical-align:top;text-align:left}.bl-grid thead th{background:var(--card2)}.bl-grid .bl-name{white-space:nowrap}.bl-grid td.bl-bad{background:rgba(255,107,107,.12)}
.ov-wrap{overflow:auto;max-height:75vh}#ov-ft,#fl-table{border-collapse:separate;border-spacing:0}#ov-ft th,#ov-ft td,#fl-table th,#fl-table td{border-right:1px solid var(--border);border-bottom:1px solid var(--border);padding:3px 4px;text-align:center;font-size:12px;position:static;background:var(--card)}
#ov-ft thead th,#fl-table thead th{position:sticky;top:0;z-index:2}#ov-ft th.ov-first,#ov-ft td.ov-first,#fl-table th.ov-first,#fl-table td.ov-first{position:sticky;left:0;z-index:1;text-align:left;white-space:nowrap;min-width:230px}#ov-ft thead th.ov-first,#fl-table thead th.ov-first{z-index:3}#ov-ft td.ov-first button,#fl-table td.ov-first button{margin-left:6px}
#ov-ft td.ov-c,#fl-table td.ov-c{cursor:pointer}#ov-ft td.ov-c:hover,#fl-table td.ov-c:hover{background:#1d2a3f}.ov-pair{display:flex;gap:3px;justify-content:center}.ov-s{width:56px;height:46px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:4px;overflow:hidden}
.ov-s img{max-width:56px;max-height:34px;display:block;background:#000}.ov-s small{font-size:10px;line-height:1.2;color:var(--muted)}.ov-y{color:var(--ok);font-weight:700}.ov-n{color:var(--err);font-weight:700;font-size:15px}
#ov-ft.big .ov-s,#fl-table.big .ov-s{width:112px;height:86px}#ov-ft.big .ov-s img,#fl-table.big .ov-s img{max-width:112px;max-height:72px}
.pencil{padding:2px 9px;font-size:15px;line-height:1.2;margin-right:4px}
#statbar{display:flex;align-items:center;gap:6px 18px;flex-wrap:wrap;max-width:1364px;margin:6px auto 0;padding:6px 14px;border-radius:8px;background:var(--card);border:2px solid var(--border);box-sizing:border-box;width:calc(100% - 36px);font-size:13px}
#statbar.s-problem{border-color:var(--err)}#statbar.s-review{border-color:var(--warn)}#statbar.s-ok{border-color:var(--ok)}#statbar:empty{display:none}
#statbar .sg{display:flex;align-items:center;gap:6px;flex-wrap:wrap}#statbar .sg>b{color:var(--muted);font-weight:600}#statbar button.st{border-radius:12px;padding:1px 10px;font-size:13px}
#statbar button.st.p{color:var(--err);border-color:var(--err)}#statbar button.st.r{color:var(--warn);border-color:var(--warn)}#statbar button.st.h{color:var(--ok);border-color:var(--ok)}
.mag{padding:5px 9px;line-height:0}.mag svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:2.2;stroke-linecap:round}.mag.on{background:var(--accent);border-color:var(--accent);color:#06121f}
.chipb{cursor:pointer}.chipb:hover{filter:brightness(1.35);outline:1px solid currentColor}
.flash,.flash>td,.flash>th{animation:flash 1.7s}@keyframes flash{0%,65%{background:rgba(74,163,255,.38)}100%{background:transparent}}
.dz-over{outline:2px dashed var(--accent);outline-offset:-2px;background:rgba(74,163,255,.18)!important}#dz-prev img{max-width:260px;max-height:150px;display:block;background:#000;border-radius:4px;margin:6px 0}
.ov-s small{white-space:nowrap}.ov-s.both{width:115px}.ov-s.note{width:115px}.ov-s.note .fl-same{white-space:normal;text-align:center}#fl-table.big .ov-s.both,#fl-table.big .ov-s.note{width:227px}[data-dgt]{cursor:grab}
.bigbtn{border:2px solid var(--bc,#4aa3ff);background:transparent;color:var(--fg);border-radius:10px;padding:7px 16px;font-size:14px;font-weight:600;cursor:pointer}.bigbtn:hover{background:rgba(255,255,255,.08)}
.bigbtn.v{--bc:#a78bfa}.bigbtn.f{--bc:#fb923c}.bigbtn.on{background:var(--bc);color:#111}
.bl-grid .sc-Playfield{--sc:74,163,255}.bl-grid .sc-Backglass{--sc:190,60,255}.bl-grid .sc-FullDMD{--sc:45,212,191}.bl-grid .sc-Topper{--sc:244,114,182}.bl-grid .sc-none{--sc:154,166,184}
.bl-grid td[class*="sc-"]{background:rgba(var(--sc),.10)}.bl-grid thead th[class*="sc-"]{background:rgba(var(--sc),.28);border-top:3px solid rgb(var(--sc));color:var(--fg)}.bl-grid td.bl-bad[class*="sc-"]{background:rgba(255,107,107,.22)}
.fl-same{font-size:11px;color:var(--muted);font-style:italic}.fl-copy .ov-s{opacity:.55}#fl-table td.ov-c small.mm-copy{display:block}
#pv-zoom{position:fixed;right:16px;bottom:16px;z-index:40;display:none;background:var(--card);border:2px solid var(--accent);border-radius:8px;padding:8px;max-width:440px;font-size:12.5px;pointer-events:none}#pv-zoom img{max-width:420px;max-height:320px;display:block;background:#000;margin-bottom:4px}
#ov-zoom{position:fixed;right:16px;bottom:16px;z-index:40;display:none;background:var(--card);border:2px solid var(--accent);border-radius:8px;padding:8px;max-width:440px;font-size:12.5px;pointer-events:none}#ov-zoom img{max-width:420px;max-height:320px;display:block;background:#000}
.me-panels{display:grid;grid-template-columns:1fr 1fr;gap:12px}.me-panel{border:1px solid var(--border);border-radius:8px;padding:8px 10px;background:var(--card2);min-width:0}
.me-ph{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:6px}.me-file{display:flex;gap:8px;align-items:center;padding:2px 6px;border-radius:5px;cursor:pointer}
.me-file.sel{background:#1f4f8f}.me-file .nm{flex:1;min-width:0;overflow-wrap:anywhere}.me-view{margin-top:8px}.me-view img,.me-view video{width:auto;height:auto;max-width:100%;max-height:280px;display:block;background:#000;border-radius:4px}
.me-view audio{width:100%}.me-foot{margin-top:10px;display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center}.me-foot select{max-width:230px}.me-plan{flex-basis:100%;font-size:12.5px}
.me-empty{display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--border)}.me-block h2{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
@media(max-width:900px){.me-panels{grid-template-columns:1fr}}
.mg-wrap{overflow-x:auto}#mg-table{border-collapse:collapse;width:100%}#mg-table th,#mg-table td{position:static;border:1px solid var(--border);padding:4px 6px;text-align:center;font-size:12.5px}
#mg-table th:first-child,#mg-table td:first-child{text-align:left}#mg-table th small{display:block;color:var(--muted);font-weight:400}#mg-table td.mg-name{white-space:nowrap}
.lpw{padding:10px 0;border-bottom:1px solid var(--border)}.lpw h3{font-size:14px;margin:0 0 4px}.lpw table td{padding:3px 6px}
.lpw input.lp-sec{width:120px}.lpw input.lp-sec.bad{border-color:var(--err)}.lpw .lp-after td{opacity:.45}.lpw select.lp-add{max-width:520px}
main{padding:14px 18px;max-width:1400px;margin:0 auto}
.card{background:var(--card2);border:1px solid var(--border);border-left:3px solid var(--accent);border-radius:8px;padding:12px 14px;margin:0 0 14px}
.card h2{font-size:15px;margin:0 0 8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:8px 16px}
label{display:flex;flex-direction:column;gap:3px;font-size:12.5px;color:var(--muted)}label.ck{flex-direction:row;align-items:center;gap:8px;color:var(--fg);font-size:14px}
input[type=text],input[type=number]{background:#0f131a;color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:6px 8px;font:inherit}
button{background:transparent;color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:6px 14px;font:inherit;cursor:pointer}
button.primary{background:#1f6feb;border-color:#1f6feb}button:disabled{opacity:.45;cursor:default}button:hover:not(:disabled){border-color:var(--accent)}
.ok{color:var(--ok)}.warn{color:var(--warn)}.err{color:var(--err)}.muted{color:var(--muted)}.small{font-size:12.5px}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:8px 0}
.legend span{display:inline-flex;align-items:center;gap:5px;margin-right:14px}.sw{width:14px;height:10px;border:2px solid;display:inline-block}
table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid var(--border);padding:6px;vertical-align:top;text-align:left}
th{position:sticky;top:61px;background:var(--card);font-size:12.5px;color:var(--muted)}td img{width:100%;height:100%;display:block;border-radius:4px;background:#000}td:nth-child(2){overflow-wrap:anywhere}td button{white-space:nowrap}td.v{font-size:13px}.pos b{color:#fff;font:700 14.5px/1.5 'Segoe UI',system-ui,sans-serif;margin-right:6px}td select{max-width:100%}.pos{margin-bottom:8px}
td.v{font-family:Consolas,monospace;font-size:12.5px;white-space:nowrap}.pill{display:inline-block;border:1px solid var(--border);border-radius:10px;padding:0 8px;font-size:12px}
.chip{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;font-weight:600;margin:0 4px 4px 0}
.chip.applied{background:#1a7f37;color:#fff}.chip.changed{background:#9a6700;color:#fff}.chip.edited{background:#1f4f8f;color:#fff}
.pills button{border-radius:14px;padding:2px 12px;font-size:13px}.pills button.on{border-color:var(--accent);background:#14304f}
#banner{margin:0 0 12px}#banner div{padding:8px 12px;border-radius:6px;border:1px solid var(--border);background:var(--card2)}
progress{width:260px}
.sides{display:flex;gap:10px;flex-wrap:wrap;color:var(--fg)}.sides input{width:64px}
.pv{position:relative;width:clamp(200px,27vw,320px);aspect-ratio:16/9}.pv img{position:absolute;inset:0}.pv .ov{position:absolute;box-sizing:border-box;pointer-events:none;border:2px solid}
.pv .red{position:absolute;border:2px solid var(--c-new);box-sizing:border-box;pointer-events:none}.ov.blue{border-color:var(--c-popper)}.ov.purple{border-color:var(--c-vpx)}.ov.green{border-color:var(--c-box)}.ov.orange{border-color:var(--c-frame)}
select{background:#121720;color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:7px 9px;font:inherit}
.pick{position:relative;display:inline-block;width:min(520px,100%);vertical-align:middle}.pick input{width:100%}
.picklist{position:absolute;left:0;right:0;top:100%;z-index:20;max-height:320px;overflow:auto;background:var(--card2);border:1px solid var(--border);border-radius:6px;margin-top:2px;box-shadow:0 8px 24px rgba(0,0,0,.5);text-align:left}
.pickitem{padding:5px 9px;cursor:pointer;font-size:14px}.pickitem:hover{background:#1d2a3f}
input[type=color]{width:26px;height:20px;padding:0;border:1px solid var(--border);border-radius:4px;background:none;cursor:pointer;vertical-align:middle}
.pv.big .ov{border-width:2px}.shows{display:flex;gap:14px;flex-wrap:wrap;margin:6px 0 0}.shows label{flex-direction:row;align-items:center;gap:5px;color:var(--fg);font-size:13px}
.pv{cursor:zoom-in}
#modal,#hm{position:fixed;inset:0;background:rgba(0,0,0,.75);display:none;z-index:20;overflow:auto;padding:12px 0}
#modal .box,#hm .box{margin:auto;background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px 16px;max-width:96vw}
#modal .pv.big{width:min(1280px,92vw);height:auto;aspect-ratio:16/9;cursor:default}#modal .pv.big img{width:100%;height:100%}
#modal .ctl{display:grid;grid-template-columns:repeat(4,auto) 1fr;gap:6px 14px;align-items:center;margin-top:10px}
#modal .side{display:flex;align-items:center;gap:4px}#modal .side input{width:64px}#modal .side button{padding:2px 9px}
#modal .pv.big .red{pointer-events:auto;cursor:move}#modal .pv.big{cursor:crosshair;user-select:none;touch-action:none}
#modal kbd{border:1px solid var(--border);border-radius:4px;padding:0 5px;font-size:11px;background:#0f131a}
#hm .box{width:min(900px,94vw)}#hm .scr{position:relative}#hm .scr.bad{border-color:var(--err);border-width:3px}#hm .scr span,#hm .scr b{position:relative;z-index:1}
.win{position:absolute;border:2px dashed var(--err);background:rgba(255,107,107,.15)}
.scr{position:relative}.scr b,.scr>span{position:relative;z-index:1}
.scr>.badge{position:absolute;top:6px;left:6px;z-index:2;font-size:11px;font-weight:700;line-height:1.5;padding:0 8px;border-radius:10px;border:1px solid;background:var(--card)}
.badge.swapped,.badge.changed{color:var(--warn);border-color:var(--warn)}.badge.unsaved{color:var(--accent);border-color:var(--accent)}.pp{position:absolute;box-sizing:border-box;border:2px dashed;pointer-events:none}
.sw{display:inline-block;width:14px;height:10px;margin-right:6px;box-sizing:border-box}#pp-legend{display:flex;flex-wrap:wrap;gap:4px 18px;margin:4px 0 0}#vw-table{width:100%;border-collapse:collapse;margin:8px 0}#vw-table th,#vw-table td{position:static;border:1px solid var(--border);padding:6px 8px;text-align:left;vertical-align:top;font-size:13px}#vw-table td{min-width:110px;overflow-wrap:anywhere}.vw+.vw{margin-top:4px}.tag{display:inline-block;font-size:11px;font-weight:700;line-height:1.5;padding:0 7px;border-radius:9px;border:1px solid}.tag.blank{color:var(--err);border-color:var(--err)}.tag.default{color:var(--warn);border-color:var(--warn)}.tag.label{color:var(--muted);background:var(--bg);border-color:var(--bg)}.tag.other{color:var(--accent);border-color:var(--accent)}#lr-body ul{margin:4px 0;padding-left:18px}
</style></head><body>
<header><div class="brand"><a href="https://github.com/Ltek" target="_blank" rel="noopener" title="LTek on GitHub"><img class="logo" alt="LTek" width="40" height="40" src="data:image/png;base64,__LOGO__"></a>
<h1>VPX Screen Manager</h1><span id="ver">v__VERSION__</span></div><span id="upd" class="small"></span>
<button id="chk-btn" title="Install a newer version from GitHub and restart into it">Check for app update</button>
<span id="ml-text" class="small muted"></span>
<button id="ml-btn" style="display:none"></button>
<button id="ml-set" style="display:none" title="Switch the plugin on and rank it above Nixie in VPinballX.ini">Set up MediaLoop</button>
<button id="stop-btn" title="Stop the app (it also stops by itself a few minutes after you close this page)">Stop</button></header>
<nav id="bar">
<button class="stepbtn" id="bar-inspect"><span class="t">Inspect</span><span class="n">what needs fixing or a look</span></button>
<button class="stepbtn" id="bar-table"><span class="t">Editor</span><span class="n">one table: media, screens, MediaLoop</span></button>
<button class="stepbtn" id="bar-files"><span class="t">Files</span><span class="n">every table's media, as pictures</span></button>
<button class="stepbtn" id="bar-dmd"><span class="t">DMD Position</span><span class="n">put the DMD in its box</span></button>
<button class="stepbtn" id="bar-setup"><span class="t">Setup</span><span class="n" id="cfg-sum">folders, MediaLoop</span></button>
<button class="stepbtn" id="bar-all"><span class="t">Inspect (old)</span><span class="n" id="at-sum">what needs fixing or a look</span></button>
<button class="stepbtn" id="bar-media"><span class="t">Media Map (old)</span><span class="n" id="mg-sum">every table's media at a glance</span></button>
<button class="stepbtn" id="bar-overview"><span class="t">Overview (old)</span><span class="n">now Inspect and Files</span></button>
</nav>
<div id="statbar" role="status"></div>
<div id="jobbar" role="status" aria-live="polite"></div>
<main id="main">
<div id="banner"></div>
<div id="tab-dmd">
<div class="card"><h2>Scan</h2>
 <div class="row">
  <label class="ck"><input type="checkbox" id="s-keep4"> Keep the DMD 4:1, centered in the box (otherwise it fills the box)</label>
  <label class="ck"><input type="checkbox" id="s-force"> Also tick tables that need a look (an open box or a lit frame)</label>
 </div>
 <div class="row"><button class="primary" id="scan-new" title="Measure only the tables that are new, or whose FullDMD video or picture changed, since the last scan. The others keep their last measurement (their positions now are read again).">Scan New</button>
  <button id="scan" title="Measure every table again">Scan All</button>
  <button id="show-scanned" title="Show the tables already measured, as they were measured, without measuring anything">Show Scanned</button>
  <input type="text" id="only" placeholder="or only tables with this in their name" style="width:300px"><button id="scan-only">Scan these</button>
  <span id="prog"></span></div>
 <div class="small muted">A scan changes nothing: it measures each table's FullDMD media and shows what it would do. <strong>Scan New</strong> measures only new or changed tables (the first time, all of them); <strong>Scan All</strong> measures every table again; <strong>Show Scanned</strong> only shows the tables measured before, without measuring. Tables this app fixed (still at the position it wrote) are under <em>Fixed</em>.</div>
</div>
</div>
<div id="tab-all" style="display:none">
<div class="card" id="at-box"><h2>Inspect (old)</h2> <div class="small muted">Every table, with what needs fixing (<b>Problem</b>), what it lacks for your front end (<b>Review</b>) and what is fine (<b>Healthy</b>). Open a row to see what shows where and when. <b>Edit</b> opens the table in the Editor, where it is fixed. Tick tables and press <b>Fix selected</b> to do every fix the app can make for them, after you see the list.</div>
 <div class="row" id="at-front"><span class="small muted">Fix the media for:</span><button class="pill" data-f="popper">PinUP Popper</button><button class="pill" data-f="vpx">VPX 10.9's own front end</button><label class="ck small"><input type="checkbox" id="at-other"> <span id="at-other-l">Show the other front end</span></label></div>
 <div class="gu-rec small" id="at-rec"></div>
 <div class="row pills" id="at-status"></div>
 <div class="row pills" id="at-kinds"></div>
 <div class="row"><input type="text" id="at-search" placeholder="Search tables" style="min-width:240px"><button id="at-again">Check again</button><span id="at-busy" class="small muted"></span></div>
 <div class="row"><button id="at-selall">Select all shown</button><button id="at-selnone">Select none</button><button class="primary" id="at-fixsel" disabled>Fix selected</button><span class="small muted" id="at-selnote"></span></div>
 <div class="row"><button class="pill" id="at-blank" title="Only the tables with a screen that shows nothing, one row each, with every screen in the menu and while playing">Blank screens</button><span class="small muted" id="at-blank-note"></span></div>
 <table id="at-table"><thead id="at-head"></thead><tbody id="at-rows"></tbody></table>
 <div id="bl-wrap" style="display:none;overflow-x:auto"><table id="bl-table" class="at-views bl-grid"><thead id="bl-head"></thead><tbody id="bl-rows"></tbody></table></div>
</div>
</div>
<div id="tab-media" style="display:none">
<div class="card" id="mg-box"><h2>Media Map (old)</h2> <div class="small muted">Every table's media, one column per type, for your front end. <span class="mm-ok">✓</span> it has its own file · <span class="mm-copy">copy</span> it has none, but the other side does · <span class="mm-blank">&lt;blank&gt;</span> neither side has one. Click a cell or <b>Edit</b> to open the table in the Editor.</div>
 <div class="row" id="mg-front"><span class="small muted">Fix the media for:</span><button class="pill" data-f="popper">PinUP Popper</button><button class="pill" data-f="vpx">VPX 10.9's own front end</button><label class="ck small"><input type="checkbox" id="mg-both"> Show both sides</label></div>
 <p class="small" id="mg-popper"></p>
 <div class="row pills" id="mg-status"></div>
 <div class="row pills" id="mg-types"></div>
 <div class="row"><input type="text" id="mg-search" placeholder="Search tables" style="min-width:240px"><button id="mg-again">Check again</button><span id="mg-busy" class="small muted"></span></div>
 <div class="row"><button id="mg-selall">Select all shown</button><button id="mg-selnone">Select none</button><button class="primary" id="mg-fixsel" disabled>Fix selected</button><span class="small muted" id="mg-selnote"></span></div>
 <div class="mg-wrap"><table id="mg-table"><thead id="mg-head"></thead><tbody id="mg-rows"></tbody></table></div>
</div>
</div>
<div id="tab-overview" style="display:none">
<div class="card" id="ov-box"><h2>Overview (old)</h2> <div class="small muted">Every table in three views: <b>Inspect</b> (what needs work), <b>Screens</b> (what each monitor shows in the menu and while playing) and <b>Files</b> (a picture of every file, 10.9 and Popper). Filters, ticks and <b>Fix selected</b> stay as you switch.</div>
 <div class="row" id="ov-views"><span class="small muted">View:</span><button class="pill" data-v="inspect">Inspect</button><button class="pill" data-v="screens">Screens</button><button class="pill" data-v="files">Files</button></div>
 <div class="row" id="ov-front"><span class="small muted">Fix the media for:</span><button class="pill" data-f="popper">PinUP Popper</button><button class="pill" data-f="vpx">VPX 10.9's own front end</button></div>
 <div class="row pills" id="ov-status"></div>
 <div class="row pills" id="ov-kinds"></div>
 <div class="row"><input type="text" id="ov-search" placeholder="Search tables" style="min-width:240px"><button id="ov-again">Check again</button><label class="ck small" id="ov-big-l"><input type="checkbox" id="ov-big"> Large thumbnails</label><span class="small muted" id="ov-when"></span></div>
 <div class="row"><button id="ov-selall">Select all shown</button><button id="ov-selnone">Select none</button><button class="primary" id="ov-fixsel" disabled>Fix selected</button><span class="small muted" id="ov-selnote"></span></div>
 <div id="ov-inspect"><table id="ov-table"><thead id="ov-head"></thead><tbody id="ov-rows"></tbody></table></div>
 <div id="ov-screens" style="display:none;overflow-x:auto"><table id="ov-bl" class="at-views bl-grid"><thead id="ov-bl-head"></thead><tbody id="ov-bl-rows"></tbody></table></div>
 <div id="ov-files" style="display:none"><div class="ov-wrap"><table id="ov-ft"><thead id="ov-ft-head"></thead><tbody id="ov-ft-rows"></tbody></table></div></div>
</div>
<div id="ov-zoom"></div>
</div>
<div id="tab-inspect" style="display:none">
<div class="card" id="in-box"><h2>Inspect</h2> <div class="small muted">Every table: what needs fixing (<b>Problem</b>), what it lacks for your front end (<b>Review</b>) and what is fine (<b>Healthy</b>). <b>Compact</b> lists the tables and opens one for its detail. <b>Full</b> shows every table's screens side by side, in the menu and while playing. Tick tables and press <b>Fix selected</b> to do every fix the app can make for them, after you see the list.</div>
 <div class="row" id="in-views"><span class="small muted">View:</span><button class="bigbtn v" data-v="compact" title="One row per table; open a row for its detail">Compact</button><button class="bigbtn v" data-v="full" title="Every table's screens side by side, in the menu and while playing">Full</button><span class="small muted" style="margin-left:18px">Recommend fixes for:</span><button class="bigbtn f" data-f="popper">PinUP Popper</button><button class="bigbtn f" data-f="vpx">VPX 10.9's own front end</button><label class="ck small" style="margin-left:14px"><input type="checkbox" id="in-other"> <span id="in-other-l">Show VPX 10.9's menu too</span></label><button class="small" id="in-rec-btn" title="Show or hide the recommended setup" style="margin-left:14px">&#9432; Recommended setup</button></div>
 <div class="gu-rec small" id="in-rec" style="display:none"></div>
 <div class="row pills" id="in-status"></div>
 <div class="row pills" id="in-kinds"></div>
 <div class="row"><input type="text" id="in-search" placeholder="Search tables" style="min-width:240px"><button id="in-again">Check again</button><span class="small muted">Per page:</span><select id="in-size"></select><span id="in-pager"><button id="in-prev" title="Previous page">&#9664;</button> <span class="small" id="in-range"></span> <button id="in-next" title="Next page">&#9654;</button></span><span class="small muted" id="in-when"></span></div>
 <div class="row"><button id="in-selall">Select all shown</button><button id="in-selnone">Select none</button><button class="primary" id="in-fixsel" disabled>Fix selected</button><span class="small muted" id="in-selnote"></span></div>
 <div id="in-compact"><table id="in-table"><thead id="in-head"></thead><tbody id="in-rows"></tbody></table></div>
 <div id="in-full" style="display:none;overflow-x:auto"><table id="in-bl" class="at-views bl-grid"><thead id="in-bl-head"></thead><tbody id="in-bl-rows"></tbody></table></div>
</div>
</div>
<div id="tab-files" style="display:none">
<div class="card" id="fl-box"><h2>Files</h2> <div class="small muted">Every table's media, one column per type, as pictures of the files, for your front end. <span class="mm-ok">✓</span> it has its own file · <span class="mm-copy">copy</span> it has none, but the other side does · <span class="mm-blank">&lt;blank&gt;</span> neither side has one. Click a picture or <b>Edit</b> to open the table in the Editor. Point at a picture to see it larger.</div>
 <div class="row" id="fl-front"><span class="small muted">Recommend fixes for:</span><button class="bigbtn f" data-f="popper">PinUP Popper</button><button class="bigbtn f" data-f="vpx">VPX 10.9's own front end</button><label class="ck small" style="margin-left:14px"><input type="checkbox" id="fl-both"> Show both sides</label><label class="ck small"><input type="checkbox" id="fl-big"> Large thumbnails</label><button class="small" id="fl-rec-btn" title="Show or hide the recommended setup" style="margin-left:14px">&#9432; Recommended setup</button></div>
 <div class="gu-rec small" id="fl-rec" style="display:none"></div>
 <p class="small" id="fl-popper"></p>
 <div class="row pills" id="fl-status"></div>
 <div class="row pills" id="fl-types"></div>
 <div class="row"><input type="text" id="fl-search" placeholder="Search tables" style="min-width:240px"><button id="fl-again">Check again</button><span class="small muted">Per page:</span><select id="fl-size"></select><span id="fl-pager"><button id="fl-prev" title="Previous page">&#9664;</button> <span class="small" id="fl-range"></span> <button id="fl-next" title="Next page">&#9654;</button></span><span class="small muted" id="fl-busy"></span></div>
 <div class="row"><button id="fl-selall">Select all shown</button><button id="fl-selnone">Select none</button><button class="primary" id="fl-fixsel" disabled>Fix selected</button><span class="small muted" id="fl-selnote"></span></div>
 <div class="ov-wrap"><table id="fl-table"><thead id="fl-head"></thead><tbody id="fl-rows"></tbody></table></div>
</div>
</div>
<div id="pv-zoom"></div>
<div id="tab-pick" style="display:none">
<div class="card"><p style="margin:0"><button id="ed-back" style="display:none">← Inspect</button> Table <span class="pick"><input type="text" id="sw-table" placeholder="Select Table"></span><button id="sw-none" class="clear" title="No table" aria-label="No table">✕</button> <span id="ed-healthy" class="tag at-healthy" style="display:none" title="Health check: no problems found">Healthy</span> <button id="sw-refresh" title="Read the table's files again: after you change them, or after playing it">Refresh table info</button> <button id="sw-health">Check health</button> <button id="ed-undo">Undo last change</button> <button id="ed-launch">Launch</button> <span class="small muted" id="ed-undo-what"></span></p>
 <div class="small muted">Everything about one table: what its screens show, its health, MediaLoop and media. Pick one here, or with <b>Edit</b> on Inspect or Media Map. A change goes only into the chosen table's .ini and medias folder, backed up first. Close VPX first.</div></div>
<div class="card" id="th-box" style="display:none"><h2>Health</h2><div id="th-list"></div></div>
</div>
<div id="tab-table" style="display:none">
<div class="card" id="vw-box" style="display:none"><h2>Media <label class="ck small" style="font-weight:400;margin-left:10px"><input type="checkbox" id="vw-prio"> Show priorities</label></h2>
 <div class="small muted">What the table has for each type: 10.9's <b>medias</b> folder, PinUP Popper's POPMedia, and what draws its screen while playing. Drop a file on a 10.9 or Popper cell to add it there as that type, or <b>Edit</b> a type to see its files, add one, or copy between the two sides. Nothing is overwritten unless you tick <b>Replace</b>, and then the old file is kept.</div>
 <div id="me-blocks"></div>
</div>
<details class="card sec" id="sw-box" open><summary><h2>Screen Layout &amp; Swapper</h2></summary> <div class="small muted" id="sw-caption">Your screens, left to right</div>
 <div class="gu-rec small" id="ed-rec"></div>
 <label class="ck small"><input type="checkbox" id="pp-show"> Show PinUP Popper screens</label>
 <div id="pp-legend" class="small"></div>
 <div id="sw-map"></div>
 <p class="small" id="pp-note" style="margin:4px 0"></p>
 <div class="small" id="sw-off"></div>
 <p class="small" id="sw-state" style="margin:6px 0 0"></p>
 <p id="sw-buttons" style="display:none"><button class="primary" id="sw-apply">Save for this table</button> <button id="sw-reset">Use screen defaults</button> <button id="sw-undo">Undo last change</button> <button id="sw-launch">Launch</button></p>
 <p class="small muted" id="sw-howto" style="margin-bottom:0">Choose under a screen what it shows; picking what another screen shows swaps the two. Saving changes only that table's .ini (the old one is kept in its vpxwiz-backup folder). Close VPX first. A screen is listed once VPX has used it.</p>
</details>
<details class="card sec" id="lp-box" style="display:none" open><summary><h2>MediaLoop: what plays on each window</h2></summary>
 <div class="small muted">For this table only: the videos and pictures VPX MediaLoop plays on each window, how long each one plays, and
 whether it should show instead of the table's B2S backglass or PuP pack. Saved in the table's .ini (backed up first; <b>Undo last change</b> takes it back). Close VPX first.</div>
 <p class="small" id="lp-off"></p>
 <div id="lp-windows"></div>
 <details class="small"><summary>Run times</summary><div class="muted" style="margin:6px 0">One per file, in the order they play. <b>7</b> seconds (a shorter video loops, a longer one is cut) ·
  empty: the default (a video to its end, a picture its picture time) · <b>E</b> a video to its end · <b>S</b> stays until the table ends (nothing after it plays) ·
  <b>R4-10</b> a random time between 4 and 10 seconds · <b>L3</b> a video 3 times · <b>O</b> before any of them: once, only the first time round (O, O5, OE, OR3-6).</div></details>
 <p><button class="primary" id="lp-save">Save for this table</button> <button id="lp-undo">Undo last change</button> <span id="lp-busy" class="small muted"></span></p>
</details>
<details class="card sec" id="lr-box" style="display:none"><summary><h2>Last run</h2></summary> <span class="small muted">what VPX did the last time it ran this table (vpinball.log): the monitor each window opened on, PuP files not found, plugin errors. Press Refresh table info after playing.</span><div id="lr-body"></div></details>
</div>
<div id="fx"><div class="box"><h2 style="margin-top:0">Fix selected</h2><div class="small muted" id="fx-note"></div><div id="fx-list"></div>
 <p><button class="primary" id="fx-go">Fix these</button> <button id="fx-cancel">Cancel</button> <span class="small muted" id="fx-busy"></span></p></div></div>
<div id="dz"><div class="box" style="max-width:580px"><h2 style="margin-top:0" id="dz-title"></h2><div class="small muted" id="dz-table"></div>
 <div id="dz-prev"></div>
 <p id="dz-type-l"><label>Save it as <select id="dz-type"></select></label></p>
 <p>Put it in: <label class="ck"><input type="checkbox" id="dz-vpx"> VPX (medias)</label> <label class="ck"><input type="checkbox" id="dz-popper"> Popper</label></p>
 <p><label class="ck small" title="Otherwise it is added beside a file already there, as (2)"><input type="checkbox" id="dz-repl"> Replace the file there instead (it is kept)</label></p>
 <div class="small" id="dz-plan"></div>
 <p><button class="primary" id="dz-go">Add</button> <button id="dz-cancel">Cancel</button></p>
 <div class="small muted">Undo last change (in the Editor) takes it back. Drops can be switched off under Setup.</div></div></div>
<div id="tab-setup" style="display:none">
<details class="card" id="nm-box"><summary><h2 style="display:inline">Screen Defaults</h2> <span class="small muted">what each screen shows for tables without screens of their own</span></summary>
 <div class="small muted">What each screen shows for every table without screens of its own (VPinballX.ini, backed up first). Close VPX first.</div>
 <div id="nm-screens"></div>
 <p><button class="primary" id="nm-save">Save screen defaults</button> <button id="nm-undo">Undo last change</button></p>
</details>
<div class="card" id="cfg-box"><h2>App config</h2> <div class="small muted">Folders and screen settings are found by the app; there is normally no need to change them.</div>
 <div class="grid">
  <label>10.9 Tables folder <input type="text" id="s-tables"><span id="ok-tables" class="small"></span></label>
  <label>10.8 DmdDevice.ini (the 10.8 positions) <input type="text" id="s-dmddevice"><span id="ok-dmddevice" class="small"></span></label>
  <label>DMD screen's top-left on the desktop (X,Y) <input type="text" id="s-origin"><span id="ok-origin" class="small"></span></label>
  <label>PinUP Popper folder (PinUPSystem) <input type="text" id="s-popper"><span id="ok-popper" class="small"></span></label>
  <label>ffmpeg <input type="text" id="s-ffmpeg"><span id="ok-ffmpeg" class="small"></span></label>
  <label>DMD screen size <input type="text" id="s-screen" placeholder="1280x720"></label>
  <label>Save ZIPs to this folder (empty: your browser's Downloads) <input type="text" id="s-savedir" placeholder="C:\\vPinball"><span id="ok-savedir" class="small"></span></label>
  <label class="ck"><input type="checkbox" id="s-autoupd"> Check for an app update when it starts, and install it (needs internet)</label>
  <label class="ck"><input type="checkbox" id="s-dropfiles"> Drop a file from File Explorer onto a cell to add it (it asks first)</label>
  <label class="ck"><input type="checkbox" id="s-dropcells"> Drag a picture from one cell to another cell of the same table to copy it (it asks first)</label>
  <label>Move every DMD's edges out by (pixels; negative: in)
   <span class="sides"><span>Top <input type="number" id="g-0" value="0"></span><span>Right <input type="number" id="g-1" value="0"></span>
   <span>Bottom <input type="number" id="g-2" value="0"></span><span>Left <input type="number" id="g-3" value="0"></span></span></label>
 </div>
</div>
<div class="card"><h2>MediaLoop</h2>
 <div class="small">A small VPX plugin that loops each table's media on the backglass, FullDMD and topper screens and draws the live DMD at the position set here. VPX 10.9 no longer shows Popper's FullDMD video under the DMD by itself, so without MediaLoop those positions have no effect. Tables with a PuP pack or backglass art do not need it.</div>
 <p class="small"><span id="ml-card"></span> <span class="muted">Install, update and set up buttons appear at the top of the page when needed.</span></p>
 <p class="small"><a href="https://github.com/Ltek/vpx-medialoop#readme" target="_blank" rel="noopener" style="color:var(--accent)">Read more about MediaLoop</a></p>
</div>
<div class="card"><h2>Changes</h2> <div class="small muted">The last change to each table made under Screens or Health. Undo DMD positions with Undo ticked on DMD Position.</div><table><tbody id="ch-rows"></tbody></table></div>
</div>
<div id="tab-dmd-results">
<div class="card" id="res-card" style="display:none"><h2>Tables</h2>
 <div class="legend small"><span><i class="sw" style="border-color:var(--c-popper)"></i>10.8 (DmdDevice.ini)</span><span><i class="sw" style="border-color:var(--c-vpx)"></i>10.9 now</span>
  <span><i class="sw" style="border-color:var(--c-new)"></i>the new DMD</span><span><i class="sw" style="border-color:var(--c-box)"></i>dark box found</span><span><i class="sw" style="border-color:var(--c-frame)"></i>frame found</span>
  <span class="muted">(colors: change them in a table's large picture)</span></div>
 <div class="row pills" id="pills"></div>
 <div class="row pills" id="fpills"><button data-e="edited">Edited</button><button data-e="not">Not edited</button>
  <input type="text" id="q" placeholder="Show only tables with this in their name or media" style="width:340px"></div>
 <div class="row"><button class="primary" id="apply">Apply ticked</button><button id="undo">Undo ticked</button>
  <button id="tick-all">Tick all shown</button><button id="tick-none">Untick all</button><span id="ticked" class="small muted"></span>
  <a id="dl" href="#" download><button type="button" title="The pictures (with the red DMD as it is now) and the report in one ZIP, to upload for a review">Download results (ZIP)</button></a>
  <button type="button" id="dl-ticked" title="Only the ticked tables, with what it takes to look into them (the grey samples, the pictures, their report rows and settings): small enough to send">Troubleshooting ZIP (ticked)</button></div>
 <div class="small muted">Click a picture to open it large and adjust that table's red box; what you change there is saved for the table and used by Apply. VPX shows it after Apply, the next time the table starts (Launch starts it; in the large picture, Apply &amp; launch does both).</div>
 <table><thead><tr><th></th><th>Table</th><th>Preview</th><th>Position</th><th></th></tr></thead><tbody id="rows"></tbody></table>
</div>
</div>
</main>
<div id="hm"><div class="box"><div class="row" style="margin:0 0 8px"><strong id="hm-title" style="flex:1"></strong><button id="hm-close">Close</button></div>
 <p class="warn" id="hm-text"></p>
 <div id="hm-map" style="display:flex;gap:8px;align-items:flex-end"></div>
 <p class="small muted" id="hm-note"></p>
 <div class="row"><button class="primary" id="hm-fix">Fix</button><button id="hm-dmd">Adjust the DMD</button><button id="hm-launch">Launch</button></div>
</div></div>
<div id="modal"><div class="box"><div class="row" style="margin:0 0 8px"><strong id="m-title" style="flex:1"></strong><button id="m-close">Close</button></div>
 <div class="shows small" id="m-shows">Show:
  <label><input type="checkbox" data-k="box"> the box found <input type="color" data-c="box" title="Color of the dark box found"><input type="color" data-c="frame" title="Color of a frame found"></label>
  <label><input type="checkbox" data-k="popper"> 10.8 <input type="color" data-c="popper" title="Color"></label>
  <label><input type="checkbox" data-k="vpx"> 10.9 now <input type="color" data-c="vpx" title="Color"></label>
  <label><input type="checkbox" data-k="red" checked> the new DMD <input type="color" data-c="new" title="Color: pick one that stands out against this video"></label>
  <label style="margin-left:auto">Brighten <input type="range" id="m-bright" min="1" max="10" step="0.5" value="1" style="width:140px"> <span id="m-bright-v">1x</span></label></div>
 <div class="pv big" id="m-pv"><img id="m-img" alt="">__OVS__<div class="red"></div></div>
 <div class="small" id="m-note" style="margin-top:6px"></div>
 <div class="ctl" id="m-ctl"></div>
 <div class="row small"><span style="color:#5b9bff">10.8: <span id="m-pop"></span></span><span style="color:#cf7bff">10.9 now: <span id="m-vpx"></span></span>
  <span style="color:#ff6b6b">New: <span class="nw" id="m-new"></span></span><span class="muted">+ moves that edge out. Saved for this table as you change it.</span></div>
 <div class="row"><button id="m-ch">Center horizontally</button><button id="m-cv">Center vertically</button>
  <button id="m-41" title="Make the new DMD 4:1 (a 128 x 32 DMD), keeping its width and its center">Make it 4:1</button>
  <span class="small muted">on the video</span>
  <span style="flex:1"></span>
  <label class="ck small" style="gap:6px">Detect with <select id="m-method"><option value="auto">Automatic</option><option value="dark">The dark box</option>
   <option value="frame">A frame (dark inside, a logo or digits allowed)</option><option value="frame-lit">A white frame round a bright inside</option></select></label>
  <button id="m-redetect">Detect again</button></div>
 <div class="small muted">Drag the red box to move it, drag one of its edges to push or pull that side, or drag outside it to draw a new one.
  Keys: <kbd>&larr;</kbd><kbd>&uarr;</kbd><kbd>&rarr;</kbd><kbd>&darr;</kbd> move 1 px (<kbd>Shift</kbd> 10 px); <kbd>Ctrl</kbd>+arrows make it wider / narrower, taller / shorter; <kbd>Esc</kbd> closes.</div>
 <div class="row small" id="m-use">Use current setting:
  <label class="ck small" style="display:inline-flex;gap:4px"><input type="checkbox" id="m-use-vpx"> 10.9</label>
  <label class="ck small" style="display:inline-flex;gap:4px"><input type="checkbox" id="m-use-popper"> 10.8</label>
  <span class="muted">for a video without a frame, where the position you have now is right</span></div>
 <div class="row"><button id="m-reset">Back to the detected box</button><button id="m-dl" title="This table only, with what it takes to look into it: small enough to send">Troubleshooting ZIP</button><span style="flex:1"></span><button id="m-apply">Apply</button><button class="primary" id="m-al">Apply &amp; launch</button></div>
</div></div>
<script>
const TOKEN = "__TOKEN__";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// what you chose on this page is kept by the app (the browser's own storage is per port, and the port changes each start)
const PREFS = __PREFS__, PT = {};
const store = {getItem: k => PREFS[k] ?? null, setItem: (k, v) => { PREFS[k] = String(v); clearTimeout(PT[k]); PT[k] = setTimeout(() =>
  fetch('/api/pref', {method:'POST', keepalive:true, headers:{'Content-Type':'application/json','X-Token':TOKEN}, body:JSON.stringify({key:k, value:PREFS[k]})}), 250); }};
let S = null, F = 'look', E = '', Q = '', TICK = new Set(), SEEN = false, GLOBAL = [0,0,0,0], GT = null, NT = {}, BYNAME = {};
F = store.getItem('fitter-group') || F; E = store.getItem('fitter-edited') || ''; Q = store.getItem('fitter-search') || '';
const SCREEN = () => (S && S.settings && S.settings.screen || '1280x720').split('x').map(Number);
function rectOf(row) {
  const keep = row.use === 'vpx' ? row.vpx_r : row.use === 'popper' ? row.popper_r : null;
  if (keep && keep.length === 4) { const [W, H] = SCREEN(), a = row.adj || [0,0,0,0];
    const x0 = Math.max(0, keep[0] - a[3]), y0 = Math.max(0, keep[1] - a[0]), x1 = Math.min(W, keep[0] + keep[2] + a[1]), y1 = Math.min(H, keep[1] + keep[3] + a[2]);
    return [x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)]; }
  const man = row.manual && row.manual.length === 4, b = man ? row.manual : row.base;
  if (!b || b.length !== 4) return null;
  const [W, H] = SCREEN(), a = row.adj || [0,0,0,0], g = man ? [0,0,0,0] : GLOBAL, s = [0,1,2,3].map(i => (g[i] || 0) + (a[i] || 0));
  const x0 = Math.max(0, b[0] - s[3]), y0 = Math.max(0, b[1] - s[0]);
  const x1 = Math.min(W, b[0] + b[2] + s[1]), y1 = Math.min(H, b[1] + b[3] + s[2]);
  return [x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)];
}
const OVS = '<div class="ov box"></div><div class="ov blue popper"></div><div class="ov purple vpx"></div>';
let SHOW = (() => { try { return Object.assign({box:false, popper:false, vpx:false, red:true}, JSON.parse(store.getItem('fitter-show') || '{}')); } catch (e) { return {box:false, popper:false, vpx:false, red:true}; } })();
function place(d, r, W, H) { if (!d) return; if (!r || r.length !== 4) { d.style.display = 'none'; return; }
  Object.assign(d.style, {display:'', left:(r[0] / W * 100) + '%', top:(r[1] / H * 100) + '%', width:(r[2] / W * 100) + '%', height:(r[3] / H * 100) + '%'}); }
function live(row) {
  const r = rectOf(row), [W, H] = SCREEN();
  document.querySelectorAll('.pv').forEach(pv => { if (pv.dataset.t !== row.table) return; const big = pv.id === 'm-pv';
    const bx = pv.querySelector('.ov.box'); if (bx) { bx.classList.toggle('green', row.method === 'dark'); bx.classList.toggle('orange', row.method !== 'dark'); }
    const vis = k => !big || SHOW[k];
    place(bx, vis('box') ? row.box_r : null, W, H); place(pv.querySelector('.ov.popper'), vis('popper') ? row.popper_r : null, W, H);
    place(pv.querySelector('.ov.vpx'), vis('vpx') ? row.vpx_r : null, W, H); });
  document.querySelectorAll('.pv').forEach(pv => { if (pv.dataset.t !== row.table) return; const d = pv.querySelector('.red');
    if (!r || (pv.id === 'm-pv' && !SHOW.red)) { d.style.display = 'none'; return; }
    Object.assign(d.style, {display:'', left:(r[0] / W * 100) + '%', top:(r[1] / H * 100) + '%', width:(r[2] / W * 100) + '%', height:(r[3] / H * 100) + '%'}); });
  document.querySelectorAll('.nw').forEach(td => { if (td.dataset.t === row.table) td.textContent = r ? r.join(',') : '-'; });
}
function liveAll() { (S && S.rows || []).forEach(live); }
let MT = null;
function sendNudge(row) {
  clearTimeout(NT[row.table]); NT[row.table] = setTimeout(() => guard(async () => {
    const body = {table:row.table, adj:row.adj}; if (!row.use) body.manual = (row.manual && row.manual.length === 4) ? row.manual : null;
    const r = await api('/api/table', body);
    Object.assign(row, r.row); live(row); syncInputs(row); if (MT === row.table) modalInfo(row); }), 350);
}
// which FullDMD media is measured: shown only when the table has a choice (medias and a PuP pack, or a pack with several files)
function srcPick(r) {
  const nm = {pup: 'PuP pack', medias: 'medias folder', b2s: 'backglass art'}, out = [];
  if ((r.sources || []).length > 1) out.push(`<label class="small">Measure <select class="srcsel" data-t="${esc(r.table)}">
    <option value="" ${r.source_pick ? '' : 'selected'}>Automatic (${esc(nm[r.source_auto] || r.source_auto)}${r.source_auto === 'pup' ? ': it draws the DMD screen' : ''})</option>
    ${r.sources.map(k => `<option value="${k}" ${r.source_pick === k ? 'selected' : ''}>${esc(nm[k] || k)}</option>`).join('')}</select></label>`);
  if (r.source === 'pup' && (r.files || []).length > 1) out.push(`<label class="small">File <select class="srcsel file" data-t="${esc(r.table)}">
    ${r.files.map(f => `<option value="${esc(f)}" ${r.file === f ? 'selected' : ''}>${esc(f)}</option>`).join('')}</select>
    <span class="warn" title="The pack shows more than one file on the DMD screen; each can leave the DMD a different place">${r.files.length} files</span></label>`);
  return out.length ? `<div class="row tight" style="margin:4px 0">${out.join(' ')}</div>` : '';
}
async function setSource(t, body) {
  const row = BYNAME[t]; if (!row) return; banner('Measuring ' + t + ' on the media chosen ...');
  await guard(async () => { const r = await api('/api/table', Object.assign({table:t}, body)); Object.assign(row, r.row); banner('');
    S.job.done_at = String(Date.now()); drawRows(); if (MT === t) openModal(t); });
}
async function setUse(t, use) {
  const row = BYNAME[t]; if (!row) return;
  await guard(async () => { const r = await api('/api/table', {table:t, use}); Object.assign(row, r.row);
    if (use) TICK.delete(t); drawRows(); if (MT === t) openModal(t); });
}
function placeManual(row, r) {  // the box as shown becomes the box placed by hand; its edge adjustments are folded into it
  const [W, H] = SCREEN();
  const x = Math.max(0, Math.min(W - 1, Math.round(r[0]))), y = Math.max(0, Math.min(H - 1, Math.round(r[1])));
  row.manual = [x, y, Math.max(8, Math.min(W - x, Math.round(r[2]))), Math.max(4, Math.min(H - y, Math.round(r[3])))];
  row.adj = [0,0,0,0]; row.use = ''; live(row); syncInputs(row); sendNudge(row);
}
function modalInfo(row) {
  $('m-note').textContent = row.note || ''; $('m-method').value = row.pick || 'auto';
  $('m-use-vpx').checked = row.use === 'vpx'; $('m-use-popper').checked = row.use === 'popper';
  $('m-use-vpx').disabled = !(row.vpx_r && row.vpx_r.length); $('m-use-popper').disabled = !(row.popper_r && row.popper_r.length);
}
function syncInputs(row) {
  if (MT === row.table) $('m-ctl').querySelectorAll('input').forEach(x => { if (document.activeElement !== x) x.value = row.adj[+x.dataset.i]; });
}
function openModal(t) {
  const row = BYNAME[t]; if (!row || !row.preview) return; MT = t;
  // no box to draw as the new DMD (none found, none placed by hand): show whichever box exists, so the picture is
  // not blank. Only when every "Show" box is still off (not once you have chosen what to see)
  if (!rectOf(row) && !SHOW.box && !SHOW.popper && !SHOW.vpx) {
    if ((row.box_r || []).length) SHOW.box = true;
    else if ((row.vpx_r || []).length) SHOW.vpx = true;
    else if ((row.popper_r || []).length) SHOW.popper = true;
    if (SHOW.box || SHOW.vpx || SHOW.popper) {
      try { store.setItem('fitter-show', JSON.stringify(SHOW)); } catch (e) {}
      document.querySelectorAll('#m-shows input').forEach(c => { c.checked = !!SHOW[c.dataset.k]; });
    }
  }
  $('m-title').textContent = t; $('m-pv').dataset.t = t; $('m-new').dataset.t = t;
  $('m-img').src = '/preview/base/' + encodeURIComponent(row.preview) + '?t=' + encodeURIComponent(S.job.done_at || '');
  $('m-pop').textContent = row.popper || '-'; $('m-vpx').textContent = row.vpx || '-';
  const can = !!row.preview;  // a table whose box was not found can still get one drawn by hand
  $('m-ctl').innerHTML = can ? ['Top','Right','Bottom','Left'].map((l, i) => `<span class="side">${l} <button data-i="${i}" data-d="-1">−</button>
    <input type="number" data-i="${i}" value="${row.adj[i]}"><button data-i="${i}" data-d="1">+</button></span>`).join('') + '<span class="small muted">Shift+click: 5 px</span>'
    : '<span class="muted">The media could not be read, so there is no picture to place the DMD on.</span>';
  const set = (i, v) => { row.adj[i] = v; live(row); syncInputs(row); sendNudge(row); };
  $('m-ctl').querySelectorAll('button').forEach(b => b.onclick = e => set(+b.dataset.i, (row.adj[+b.dataset.i] || 0) + (+b.dataset.d) * (e.shiftKey ? 5 : 1)));
  $('m-ctl').querySelectorAll('input').forEach(x => x.oninput = () => set(+x.dataset.i, parseInt(x.value || '0', 10)));
  ['m-reset','m-al','m-apply','m-ch','m-cv','m-41'].forEach(id => $(id).disabled = !can);
  modalInfo(row);
  $('modal').style.display = 'flex'; live(row); applyBright();
}
// drag in the large picture: inside the red box moves it, near an edge moves that edge, outside draws a new box
(() => {
  const pv = $('m-pv'); let drag = null;
  const toScreen = e => { const b = pv.getBoundingClientRect(), [W, H] = SCREEN(); return [(e.clientX - b.left) / b.width * W, (e.clientY - b.top) / b.height * H, W / b.width]; };
  const edgeAt = (r, x, y, k) => { const m = 8 * k, e = [];
    if (Math.abs(y - r[1]) <= m) e.push('t'); if (Math.abs(y - (r[1] + r[3])) <= m) e.push('b');
    if (Math.abs(x - r[0]) <= m) e.push('l'); if (Math.abs(x - (r[0] + r[2])) <= m) e.push('r'); return e; };
  pv.addEventListener('pointermove', e => {
    const row = BYNAME[MT]; if (!row || !row.preview) return;
    if (!drag) { const r = rectOf(row); if (!r) return; const [x, y, k] = toScreen(e), ed = edgeAt(r, x, y, k);
      const inside = x > r[0] && x < r[0] + r[2] && y > r[1] && y < r[1] + r[3];
      pv.querySelector('.red').style.cursor = pv.style.cursor = ed.length ? ({t:'ns-resize',b:'ns-resize',l:'ew-resize',r:'ew-resize'})[ed[0]] : inside ? 'move' : 'crosshair'; return; }
    const [x, y] = toScreen(e), d = drag, dx = x - d.x, dy = y - d.y; let [rx, ry, rw, rh] = d.r;
    if (d.mode === 'new') { rx = Math.min(d.x, x); ry = Math.min(d.y, y); rw = Math.abs(x - d.x); rh = Math.abs(y - d.y); }
    else if (d.mode === 'move') { rx += dx; ry += dy; }
    else { if (d.edges.includes('l')) { rx += dx; rw -= dx; } if (d.edges.includes('r')) rw += dx; if (d.edges.includes('t')) { ry += dy; rh -= dy; } if (d.edges.includes('b')) rh += dy; }
    if (d.mode === 'new' && (rw < 100 || rh < 30)) { d.cur = null; row.manual = d.was; row.adj = d.adj; live(row); return; }  // a click or a slip, not a DMD
    d.cur = [rx, ry, Math.max(8, rw), Math.max(4, rh)];
    row.manual = d.cur.map(Math.round); row.adj = [0,0,0,0]; live(row);
  });
  pv.addEventListener('pointerdown', e => {
    const row = BYNAME[MT]; if (!row || !row.preview) return; e.preventDefault(); pv.setPointerCapture(e.pointerId);
    const r = rectOf(row), [x, y, k] = toScreen(e), ed = r ? edgeAt(r, x, y, k) : [];
    const inside = r && x > r[0] && x < r[0] + r[2] && y > r[1] && y < r[1] + r[3];
    drag = {x, y, r: r || [x, y, 1, 1], mode: ed.length ? 'edge' : inside ? 'move' : 'new', edges: ed, cur: null, was: row.manual, adj: row.adj};
  });
  const end = () => { if (!drag) return; const row = BYNAME[MT], d = drag; drag = null; if (row && d.cur) placeManual(row, d.cur); };
  pv.addEventListener('pointerup', end); pv.addEventListener('pointercancel', end);
})();
document.addEventListener('keydown', e => {
  if (!MT || !e.key.startsWith('Arrow') || (document.activeElement && ['INPUT','SELECT'].includes(document.activeElement.tagName))) return;
  const row = BYNAME[MT]; if (!row || !row.preview) return; e.preventDefault();
  const r = rectOf(row); if (!r) return; const st = e.shiftKey ? 10 : 1, k = e.key;
  if (e.ctrlKey || e.metaKey) { if (k === 'ArrowRight') r[2] += st; if (k === 'ArrowLeft') r[2] -= st; if (k === 'ArrowDown') r[3] += st; if (k === 'ArrowUp') r[3] -= st; }
  else { if (k === 'ArrowRight') r[0] += st; if (k === 'ArrowLeft') r[0] -= st; if (k === 'ArrowDown') r[1] += st; if (k === 'ArrowUp') r[1] -= st; }
  placeManual(row, r);
});
$('m-ch').onclick = () => { const row = BYNAME[MT], r = row && rectOf(row); if (!r) return; const [W] = SCREEN(); r[0] = (W - r[2]) / 2; placeManual(row, r); };
$('m-41').onclick = () => { const row = BYNAME[MT], r = row && rectOf(row); if (!r) return; const [W, H] = SCREEN();
  let w = r[2], h = w / 4; if (h > H) { h = H; w = h * 4; } if (w > W) { w = W; h = w / 4; }
  const cx = r[0] + r[2] / 2, cy = r[1] + r[3] / 2;
  placeManual(row, [Math.max(0, Math.min(W - w, cx - w / 2)), Math.max(0, Math.min(H - h, cy - h / 2)), w, h]); };
$('m-dl').onclick = () => { if (MT) downloadTables([MT]); };
$('m-cv').onclick = () => { const row = BYNAME[MT], r = row && rectOf(row); if (!r) return; const [, H] = SCREEN(); r[1] = (H - r[3]) / 2; placeManual(row, r); };
$('m-redetect').onclick = () => guard(async () => {
  const t = MT, row = BYNAME[t]; if (!row) return; $('m-redetect').disabled = true; banner('Detecting ' + t + ' again ...');
  try { const r = await api('/api/table', {table:t, method:$('m-method').value, redetect:true}); Object.assign(row, r.row); banner('');
    S.job.done_at = String(Date.now()); drawRows(); openModal(t); } finally { $('m-redetect').disabled = false; }
});
document.querySelectorAll('#m-shows input').forEach(c => { c.checked = !!SHOW[c.dataset.k]; c.onchange = () => {
  SHOW[c.dataset.k] = c.checked; try { store.setItem('fitter-show', JSON.stringify(SHOW)); } catch (e) {}
  const row = BYNAME[MT]; if (row) live(row); }; });
const COLOR_DEF = {new:'#ff2a2a', popper:'#2878ff', vpx:'#be3cff', box:'#00c800', frame:'#ff8c00'};
let COLORS = (() => { try { return Object.assign({}, COLOR_DEF, JSON.parse(store.getItem('fitter-colors') || '{}')); } catch (e) { return Object.assign({}, COLOR_DEF); } })();
function applyColors() {
  const st = document.documentElement.style; Object.entries(COLORS).forEach(([k, v]) => st.setProperty('--c-' + k, v));
  document.querySelectorAll('input[type=color][data-c]').forEach(c => { c.value = COLORS[c.dataset.c] || COLOR_DEF[c.dataset.c]; });
}
document.querySelectorAll('input[type=color][data-c]').forEach(c => {
  c.addEventListener('click', e => e.stopPropagation());
  c.oninput = () => { COLORS[c.dataset.c] = c.value; try { store.setItem('fitter-colors', JSON.stringify(COLORS)); } catch (e) {} applyColors(); };
});
applyColors();
let BRIGHT = (() => { try { return parseFloat(store.getItem('fitter-bright') || '1') || 1; } catch (e) { return 1; } })();
function applyBright() {
  document.querySelectorAll('.pv img').forEach(i => { i.style.filter = BRIGHT > 1 ? `brightness(${BRIGHT})` : ''; });
  $('m-bright').value = BRIGHT; $('m-bright-v').textContent = BRIGHT + 'x';
}
$('m-bright').oninput = () => { BRIGHT = parseFloat($('m-bright').value) || 1; try { store.setItem('fitter-bright', String(BRIGHT)); } catch (e) {} applyBright(); };
function closeModal() { $('modal').style.display = 'none'; MT = null; }
$('m-close').onclick = closeModal;
$('modal').onclick = e => { if (e.target === $('modal')) closeModal(); };
document.addEventListener('keydown', e => { if (e.key === 'Escape' && MT) closeModal(); });
$('m-use-vpx').onchange = () => setUse(MT, $('m-use-vpx').checked ? 'vpx' : '');
$('m-use-popper').onchange = () => setUse(MT, $('m-use-popper').checked ? 'popper' : '');
$('m-reset').onclick = () => guard(async () => { const t = MT, row = BYNAME[t]; if (!row) return;
  const r = await api('/api/table', {table:t, adj:[0,0,0,0], manual:null, use:''}); Object.assign(row, r.row); drawRows(); openModal(t); });
$('m-apply').onclick = () => guard(async () => { const r = await api('/api/apply', {tables:[MT]}); banner(r.message, 'ok'); const t = MT; await refresh(); openModal(t); });
$('m-al').onclick = () => guard(async () => { const r = await api('/api/launch', {tables:[MT], apply_first:true}); banner('Applied, then: ' + r.message, 'ok'); const t = MT; await refresh(); openModal(t); });
async function api(path, body) {
  const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-Token':TOKEN}, body:JSON.stringify(body || {})});
  const j = await r.json().catch(() => ({error:'No answer from the app.'}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function banner(msg, kind) { $('banner').innerHTML = msg ? `<div class="${kind || ''}">${esc(msg)}</div>` : ''; }
async function guard(fn) { try { await fn(); } catch (e) { banner(e.message, 'err'); } }
function settingsFromPage() {
  return {tables:$('s-tables').value, dmddevice:$('s-dmddevice').value, origin:$('s-origin').value, ffmpeg:$('s-ffmpeg').value, save_dir:$('s-savedir').value, popper:$('s-popper').value, check_at_start:$('s-autoupd').checked,
          screen:$('s-screen').value, adjust:[0,1,2,3].map(i => parseInt($('g-' + i).value || '0', 10)), aspect:$('s-keep4').checked ? '4' : '', force:$('s-force').checked};
}
function fillSettings(s) {
  const put = (id, v) => { if (document.activeElement !== $(id)) $(id).value = v ?? ''; };
  put('s-savedir', s.save_dir);
  $('ok-savedir').innerHTML = !s.save_dir ? '<span class="muted">ZIPs go to your browser\'s Downloads</span>' : s.save_dir_ok ? '<span class="ok">\u2713 ZIPs are saved here</span>' : '<span class="warn">this folder does not exist</span>';
  put('s-tables', s.tables); put('s-dmddevice', s.dmddevice); put('s-origin', s.origin); put('s-ffmpeg', s.ffmpeg); put('s-screen', s.screen); put('s-popper', s.popper);
  $('ok-popper').innerHTML = s.popper_ok ? '<span class="ok">\u2713 found</span>' : '<span class="muted">not found: needed only to copy Popper media</span>';
  (s.adjust || [0,0,0,0]).forEach((v, i) => put('g-' + i, v)); $('s-keep4').checked = !!s.aspect; $('s-force').checked = !!s.force; $('s-autoupd').checked = !!s.check_at_start;
  const mark = (id, ok, good, bad) => $(id).innerHTML = ok ? `<span class="ok">\u2713 ${good}</span>` : `<span class="warn">${bad}</span>`;
  const missing = [!s.tables_ok && 'Tables folder', !s.ffmpeg_ok && 'ffmpeg', !s.origin_ok && 'DMD screen position'].filter(Boolean);
  $('cfg-sum').textContent = missing.length ? 'not found: ' + missing.join(', ') : 'folders, MediaLoop';
  $('cfg-sum').className = missing.length ? 'n warn' : 'n';
  mark('ok-tables', s.tables_ok, 'found', 'not found'); mark('ok-dmddevice', s.dmddevice_ok, 'found', 'not found: the 10.8 positions are not shown');
  mark('ok-origin', s.origin_ok, 'from VPinballX.ini or entered', 'unknown: enter it, for example 4480,0'); mark('ok-ffmpeg', s.ffmpeg_ok, 'found', 'not found: enter the path to ffmpeg.exe');
}
const groups = r => r.no_dmd ? 'nodmd' : !r.can ? 'none' : (r.applied_at && r.applied_match) ? 'applied' : r.note === 'already there' ? 'same' : r.do ? 'clear' : 'look';
function drawRows() {
  const rows = S.rows || []; $('res-card').style.display = rows.length ? '' : 'none';
  if (!rows.length) return;
  if (!SEEN) { rows.forEach(r => { if (r.do) TICK.add(r.table); }); SEEN = true; }
  BYNAME = {}; rows.forEach(r => BYNAME[r.table] = r); GLOBAL = (S.settings.adjust || [0,0,0,0]).slice();
  $('dl').href = '/api/export.zip?t=' + encodeURIComponent(TOKEN);
  $('dl').onclick = e => { if (S.settings.save_dir) { e.preventDefault(); saveOrDownload(null); } };
  const q = Q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const textOk = r => q.every(w => (r.table + ' ' + (r.media || '')).toLowerCase().includes(w));
  const base = rows.filter(r => textOk(r) && (!E || (E === 'edited') === !!r.edited));
  $('fpills').querySelectorAll('button').forEach(b => { const k = b.dataset.e, c = rows.filter(r => textOk(r) && (k === 'edited') === !!r.edited).length;
    b.textContent = (k === 'edited' ? 'Edited' : 'Not edited') + ` (${c})`; b.className = E === k ? 'on' : ''; });
  const n = k => base.filter(r => groups(r) === k).length;
  const P = [['look','Need a look',n('look')],['clear','Clear boxes',n('clear')],['applied','Fixed',n('applied')],['same','Already right',n('same')],['none','No box',n('none')],['nodmd','No DMD',n('nodmd')],['all','All',base.length]];
  if (!P.some(([k,,c]) => k === F && (c || k === 'all'))) F = n('look') ? 'look' : 'clear';
  $('pills').innerHTML = P.filter(([k,,c]) => c || k === 'all').map(([k,l,c]) => `<button data-f="${k}" class="${F === k ? 'on' : ''}">${l} (${c})</button>`).join('');
  $('pills').querySelectorAll('button').forEach(b => b.onclick = () => { F = b.dataset.f; store.setItem('fitter-group', F); drawRows(); });
  const shown = base.filter(r => F === 'all' || groups(r) === F);
  $('rows').innerHTML = shown.map(r => `<tr>
    <td><input type="checkbox" class="tk" data-t="${esc(r.table)}" ${TICK.has(r.table) ? 'checked' : ''} ${r.can ? '' : 'disabled'}></td>
    <td><div>${r.applied_at ? (r.applied_match ? `<span class="chip applied" title="This app wrote this table's position, and it is still that">\u2713 Applied ${esc(r.applied_at)}</span>`
        : `<span class="chip changed" title="This app wrote a position for this table on ${esc(r.applied_at)}, but it is different now">Applied ${esc(r.applied_at)}, changed since</span>`) : ''}${r.edited ? '<span class="chip edited" title="You nudged it, placed it by hand, chose a detection method or Use current setting">Edited</span>' : ''}</div>
      <strong>${esc(r.table)}</strong><div class="small muted">${esc(r.media || 'no FullDMD media (medias or a PuP pack)')}</div>${r.no_dmd ? '' : srcPick(r)}
      <div class="small ${r.do ? 'ok' : r.can ? 'warn' : 'muted'}">${esc(r.note)}</div>
      <label class="ck small" style="display:flex;margin:4px 0" title="This table's backglass and FullDMD / DMD are built into its playfield video or a screen VPX draws itself, with nothing to place: skip it when scanning, and do not fix it"><input type="checkbox" class="nodmd" data-t="${esc(r.table)}" ${r.no_dmd ? 'checked' : ''}> No DMD to adjust</label>
      ${r.no_dmd ? '' : `${r.window ? `<div class="small warn">The DMD would land in the wrong place: ${esc(r.window)}.</div><button type="button" class="wh" data-t="${esc(r.table)}">Fix the FullDMD window</button>` : ''}
      <div class="small usecur" data-t="${esc(r.table)}" style="margin:4px 0">Use current setting:
        <label class="ck small" style="display:inline-flex;gap:4px"><input type="checkbox" class="uc" data-u="vpx" ${r.use === 'vpx' ? 'checked' : ''} ${r.vpx_r && r.vpx_r.length ? '' : 'disabled'}> 10.9</label>
        <label class="ck small" style="display:inline-flex;gap:4px"><input type="checkbox" class="uc" data-u="popper" ${r.use === 'popper' ? 'checked' : ''} ${r.popper_r && r.popper_r.length ? '' : 'disabled'}> 10.8</label></div>${r.method ? `<span class="pill">${esc(r.method)}${r.method === 'dark' ? ', ' + r.sides + ' sides' : ''}</span>` : ''}${r.cached ? ' <span class="pill" title="The media did not change since it was last measured">unchanged</span>' : ''}`}</td>
    <td>${r.preview ? `<div class="pv" data-t="${esc(r.table)}"><img loading="lazy" src="/preview/base/${encodeURIComponent(r.preview)}?t=${encodeURIComponent(S.job.done_at || '')}" alt="">${OVS}<div class="red"></div></div>` : ''}</td>
    <td class="v"><div class="pos" style="color:#5b9bff"><b>10.8</b> ${esc(r.popper || '-')}<div class="small muted">${esc(r.popper_from)}</div></div>
      <div class="pos" style="color:#cf7bff"><b>10.9 now</b> ${esc(r.vpx || '-')}<div class="small muted">${esc(r.vpx_from)}</div></div>
      <div class="pos" style="color:#ff6b6b"><b>New</b> <span class="nw" data-t="${esc(r.table)}">${esc(r.new || '-')}</span></div></td>
    <td><button class="ln" data-t="${esc(r.table)}" title="Start this table in VPX 10.9 (not through Popper)">Launch</button>
      ${r.can ? `<div style="margin-top:6px"><button class="ap" data-t="${esc(r.table)}" title="Write this table's new position (each file is backed up first); Launch starts the table">Apply</button></div>` : ''}</td></tr>`).join('');
  $('rows').querySelectorAll('.ap').forEach(b => b.onclick = () => guard(async () => { const r = await api('/api/apply', {tables:[b.dataset.t]}); TICK.delete(b.dataset.t); banner(r.message, 'ok'); await refresh(); }));
  $('rows').querySelectorAll('.nodmd').forEach(b => b.onchange = () => guard(async () => { TICK.delete(b.dataset.t); await api('/api/nudge', {table: b.dataset.t, no_dmd: b.checked}); await refresh(); }));
  $('rows').querySelectorAll('.pv').forEach(pv => pv.onclick = () => openModal(pv.dataset.t));
  $('rows').querySelectorAll('.srcsel').forEach(sel => sel.onchange = () => setSource(sel.dataset.t, sel.classList.contains('file') ? {file: sel.value} : {source: sel.value}));
  $('rows').querySelectorAll('.usecur .uc').forEach(c => c.onchange = () => setUse(c.closest('.usecur').dataset.t, c.checked ? c.dataset.u : ''));
  liveAll(); applyBright();
  $('rows').querySelectorAll('.tk').forEach(c => c.onchange = () => { c.checked ? TICK.add(c.dataset.t) : TICK.delete(c.dataset.t); count(); });
  $('rows').querySelectorAll('.wh').forEach(b => b.onclick = () => guard(async () => { const r = await api('/api/whole', {table: b.dataset.t}); banner(r.message, 'ok'); await refresh(); }));
  $('rows').querySelectorAll('.ln').forEach(b => b.onclick = () => guard(async () => { const r = await api('/api/launch', {tables:[b.dataset.t]}); banner(r.message, 'ok'); }));
  count();
}
function count() { $('ticked').textContent = TICK.size + ' ticked'; $('apply').disabled = $('undo').disabled = !TICK.size; }
let polling = null;
async function refresh() {
  S = await api('/api/state');
  $('ver').textContent = 'v' + S.version; fillSettings(S.settings);
  const j = S.job;
  $('scan').disabled = $('scan-only').disabled = $('scan-new').disabled = $('show-scanned').disabled = j.running;
  $('prog').innerHTML = j.running ? `<progress max="${j.total || 1}" value="${j.n}"></progress> <span class="small">${j.n} of ${j.total || '?'}: ${esc(j.table)}</span>`
    : j.error ? `<span class="err">${esc(j.error)}</span>` : j.done_at && j.shown_only ? `<span class="small ok">\u2713 ${(S.rows || []).length} table(s) measured before${j.unscanned ? `; ${j.unscanned} not measured yet (Scan New measures them)` : ''}</span>`
    : j.done_at ? `<span class="small ok">\u2713 Scanned at ${esc(j.done_at)}</span>` : '';
  drawRows();
  if (j.running && !polling) polling = setInterval(() => guard(refresh), 1000);
  if (!j.running && polling) { clearInterval(polling); polling = null; }
}
async function scan(only, isNew, cachedOnly) {
  SEEN = false; TICK = new Set();
  await api('/api/scan', {settings: settingsFromPage(), only: only ? [only] : [], new: !!isNew, cached_only: !!cachedOnly}); banner('');
  await refresh();
}
$('scan').onclick = () => guard(() => scan(''));
$('scan-new').onclick = () => guard(() => scan('', true));
$('show-scanned').onclick = () => guard(() => scan('', false, true));
$('fpills').querySelectorAll('button').forEach(b => b.onclick = () => { E = E === b.dataset.e ? '' : b.dataset.e; store.setItem('fitter-edited', E); drawRows(); });
$('q').oninput = () => { Q = $('q').value; store.setItem('fitter-search', Q); drawRows(); };
$('q').value = Q;
$('only').value = store.getItem('fitter-only') || '';
$('only').oninput = () => store.setItem('fitter-only', $('only').value);
$('scan-only').onclick = () => guard(() => { const o = $('only').value.trim(); if (!o) throw new Error('Type part of a table name first.'); return scan(o); });
$('only').onkeydown = e => { if (e.key === 'Enter') $('scan-only').click(); };
['s-tables','s-dmddevice','s-origin','s-ffmpeg','s-screen','s-savedir','s-popper'].forEach(id => $(id).onchange = () => guard(async () => { const r = await api('/api/settings', settingsFromPage()); fillSettings(r.settings); }));
[0,1,2,3].forEach(i => $('g-' + i).oninput = () => { GLOBAL = settingsFromPage().adjust; liveAll(); clearTimeout(GT); GT = setTimeout(() => guard(async () => { await api('/api/settings', settingsFromPage()); await refresh(); }), 500); });
$('s-autoupd').onchange = () => guard(async () => { const r = await api('/api/settings', {check_at_start: $('s-autoupd').checked}); fillSettings(r.settings); });
['s-keep4','s-force'].forEach(id => $(id).onchange = () => guard(async () => { const r = await api('/api/settings', settingsFromPage()); fillSettings(r.settings); banner('Scan again to see the change.', ''); }));
async function saveOrDownload(names) {  // names: null = everything
  if (S && S.settings && S.settings.save_dir) {
    await guard(async () => { banner('Saving the ZIP ...'); const r = await api('/api/export-save', {tables: names});
      banner(`Saved ${r.path} (${Math.round(r.size / 1024)} KB).`, 'ok'); });
    return true;
  }
  return false;
}
async function downloadTables(names) {
  if (!names.length) { banner('Tick the tables to send first.', 'warn'); return; }
  if (await saveOrDownload(names)) return;
  const a = document.createElement('a');
  a.href = '/api/export.zip?t=' + encodeURIComponent(TOKEN) + '&tables=' + encodeURIComponent(JSON.stringify(names));
  a.download = ''; document.body.appendChild(a); a.click(); a.remove();
}
$('dl-ticked').onclick = () => downloadTables([...TICK]);
$('tick-all').onclick = () => { document.querySelectorAll('.tk:not(:disabled)').forEach(c => { c.checked = true; TICK.add(c.dataset.t); }); count(); };
$('tick-none').onclick = () => { TICK.clear(); document.querySelectorAll('.tk').forEach(c => c.checked = false); count(); };
$('apply').onclick = () => guard(async () => {
  if (!confirm(`Write the new DMD position for ${TICK.size} table(s)? Each file is backed up first; Undo puts it back.`)) return;
  const r = await api('/api/apply', {tables:[...TICK]}); banner(r.message, 'ok'); TICK.clear(); await refresh();
});
$('undo').onclick = () => guard(async () => {
  if (!confirm(`Put back what this app changed for ${TICK.size} table(s)?`)) return;
  const r = await api('/api/undo', {tables:[...TICK]}); banner(r.message + ' Scan them again to see the positions now.', 'ok');
});
function showMediaLoop(m) {
  $('ml-text').innerHTML = m.newer || !m.found ? `<span class="warn">${esc(m.text || '')}</span>` : esc(m.text || '');
  $('ml-btn').style.display = m.newer && m.newest ? '' : 'none';
  $('ml-btn').textContent = m.installed ? 'Update MediaLoop' : 'Install MediaLoop';
  $('ml-set').style.display = m.setup ? '' : 'none';
  $('ml-card').innerHTML = m.setup ? '<span class="warn">Installed, but not set up yet.</span>' : $('ml-text').innerHTML;
}
async function mediaLoop(path) {
  $('ml-btn').disabled = $('ml-set').disabled = true;
  say('ml', path.includes('update') ? 'Installing MediaLoop ...' : 'Setting up MediaLoop ...');
  try { const r = await api(path); showMediaLoop(r.medialoop); banner(r.message, 'ok'); }
  finally { say('ml', ''); $('ml-btn').disabled = $('ml-set').disabled = false; }
}
$('ml-btn').onclick = () => guard(async () => {
  if (confirm('Install the newest MediaLoop into VPX? Close VPX first. An existing copy is kept in _previous.')) await mediaLoop('/api/medialoop-update');
});
$('ml-set').onclick = () => guard(async () => {
  if (confirm('Switch MediaLoop on in VPinballX.ini and rank it above Nixie? The file is backed up first.')) await mediaLoop('/api/medialoop-setup');
});
// A drop-down with a text search: focus lists the choices, typing filters (every word), Enter takes the first match.
function picker(input, items, value, onPick) {
  const box = input.parentNode, label = v => (items.find(x => x.v === v) || {}).t || '';
  let list = null, first = null;
  const close = () => { if (list) list.remove(); list = first = null; };
  const choose = v => { value = v; input.value = label(v); close(); input.blur(); onPick(v); };
  const show = typed => {
    close();
    const words = typed.toLowerCase().split(/\s+/).filter(Boolean);
    const hits = items.filter(x => words.every(w => (x.t + ' ' + (x.s || '')).toLowerCase().includes(w)));
    list = document.createElement('div'); list.className = 'picklist';
    hits.slice(0, 30).forEach(x => {
      const d = document.createElement('div'); d.className = 'pickitem';
      d.innerHTML = '<div></div><div class="small muted"></div>';
      d.children[0].textContent = x.t; d.children[1].textContent = x.s || '';
      d.onpointerdown = e => e.preventDefault(); d.onclick = () => choose(x.v); list.appendChild(d);
    });
    const note = hits.length > 30 ? (hits.length - 30) + ' more: type more of the name' : hits.length ? '' : 'Nothing matches.';
    if (note) { const d = document.createElement('div'); d.className = 'pickitem small muted'; d.textContent = note; list.appendChild(d); }
    first = hits.length ? hits[0] : null; box.appendChild(list);
  };
  input.autocomplete = 'off'; input.value = label(value);
  input.onfocus = () => { input.select(); show(''); };
  input.oninput = e => { e.stopPropagation(); show(input.value); };
  input.onkeydown = e => {
    if (e.key === 'Enter') { e.preventDefault(); if (first) choose(first.v); }
    else if (e.key === 'Escape') { e.preventDefault(); input.blur(); }
  };
  input.onblur = () => { close(); input.value = label(value); };
}
let SW = null, WANT = {}, SWT = '';
const nameOf = w => (SW_ALL.windows.find(x => x.id === w) || {name: w}).name;
let SW_ALL = null;  // the screen defaults, shown before a table is chosen
const shortName = id => id.replace(/ \[.*$/, '');
// PinUP Popper's screens, drawn inside the monitor they are on; those in the same spot share one box
let PP = null;
const PP_COLORS = ['#ffb020', '#3ddc97', '#ff5fa2', '#b98cff', '#40d0ff', '#ffe14d', '#ff7a45', '#8fd14f', '#d9a066', '#7f9cff', '#ffffff'];
// every box once, over all monitors, each with its own color, so one legend above the screens explains them all
function popperGroups() {
  const src = SW || SW_ALL, out = [];
  if (!PP || !src || !$('pp-show').checked) return out;
  src.screens.forEach(s => {
    const o = (PP.origins || {})[s.id];
    if (!o || !s.width) return;
    const groups = new Map();
    (PP.screens || []).forEach(p => {
      const cx = p.x + p.w / 2, cy = p.y + p.h / 2;
      if (cx < o[0] || cx >= o[0] + s.width || cy < o[1] || cy >= o[1] + s.height) return;
      const key = [p.x, p.y, p.w, p.h].join();
      groups.set(key, [...(groups.get(key) || []), p]);
    });
    [...groups.values()].forEach((list, i) => out.push({screen: s, o, i, list, color: PP_COLORS[out.length % PP_COLORS.length],
      kept: list.filter(x => (PP.keep || []).includes(x.num))}));
  });
  return out;
}
function popperBoxes(groups, s) {
  return groups.filter(g => g.screen.id === s.id).map(g => { const p = g.list[0], inset = 2 + g.i * 3;
    return `<div class="pp" style="left:calc(${100 * (p.x - g.o[0]) / s.width}% + ${inset}px);top:calc(${100 * (p.y - g.o[1]) / s.height}% + ${inset}px);width:calc(${100 * p.w / s.width}% - ${2 * inset}px);height:calc(${100 * p.h / s.height}% - ${2 * inset}px);border-color:${g.color};opacity:${g.kept.length ? 1 : .55}"></div>`; }).join('');
}
function popperLegend(groups) {
  $('pp-legend').innerHTML = groups.map(g => `<span><i class="sw" style="border:2px dashed ${g.color}"></i>${esc(g.list.map(x => x.name).join(', '))} <span class="muted">${g.list[0].w}x${g.list[0].h}</span>${g.kept.length ? ` <span class="warn">on during play: ${esc(g.kept.map(x => x.name).join(', '))}</span>` : ''}</span>`).join('');
}
function popperNote() {
  if (!PP) { $('pp-note').innerHTML = ''; return; }
  const t = (SW && PP.tables) || [];
  const lines = t.map(e => `Popper, <b>${esc(e.emulator)}</b>: ${e.keep.length ? 'keeps ' + esc(e.keep.join(', ')) + ' on during play' : 'keeps none of its screens on during play'}${e.own ? ' (set for this game)' : ''}.`);
  t.filter(e => e.warning).forEach(e => lines.push(`<span class="warn">${esc(e.warning)}</span>`));
  if ($('pp-show').checked && !(PP.screens || []).length) lines.push('<span class="warn">PinUpPlayer.ini was not found: set the PinUP Popper folder under Setup.</span>');
  $('pp-note').innerHTML = lines.join('<br>');
}
const loadPopper = async () => { PP = await api('/api/popper', SW ? {table: SW.table} : {}); drawScreens(); };
// what each screen shows: Popper's menu, VPX's table selector, and the running table
async function loadViews() {  // the Editor's Media grid: the table's files on both sides, and what shows where while playing
  if (!SW) { $('vw-box').style.display = 'none'; ED_VIEWS = null; ME = null; return; }
  const t = SW.table, [v, m] = await Promise.all([api('/api/views', {table: t}), api('/api/media-table', {table: t})]);
  if (!SW || SW.table !== t) return;
  ED_VIEWS = v; ME = m; $('vw-box').style.display = ''; drawEditor();
}
function viewsHtml(r, prio) {
  const list = r.screens || [];
  // the column says what the screen is for; a chip names an item only when it is something else
  const cell = (s, items) => (items.length ? items : [{role: '', text: '', tag: 'blank', title: 'Nothing is set for this screen'}]).map(i => {
    const other = i.role && !s.roles.includes(i.role);
    return `<div class="vw" title="${esc(i.title)}">${other ? `<span class="tag other">${esc(i.role)}</span> ` : ''}${i.tag ? `<span class="tag ${i.tag}">${{blank: 'Blank', default: 'Default media'}[i.tag]}</span> ` : ''}${i.label ? `<span class="tag label">${esc(i.label)}</span> ` : ''}${esc(i.text)}${i.file ? `<div>${esc(i.file)}</div>` : ''}${i.priority && prio ? `<div class="small muted">${esc(i.priority)}</div>` : ''}</div>`; }).join('');
  const rows = [['popper', 'Popper menu'], ['vpx', 'VPX menu'], ['play', 'Playing']].filter(x => x[0] !== 'popper' || r.popper);
  return `<tr><th></th>${list.map(s => `<th>${esc(s.roles.join(' + ') || 'Not used')}<div class="small muted">${esc(shortName(s.id))}</div></th>`).join('')}</tr>`
    + rows.map(([key, label]) => `<tr><th>${label}</th>${list.map(s => `<td>${cell(s, s[key])}</td>`).join('')}</tr>`).join('');
}
async function loadLastRun() {
  if (!SW) { $('lr-box').style.display = 'none'; return; }
  const r = await api('/api/last-run', {table: SW.table}), run = r.run;
  $('lr-box').style.display = '';
  if (!run) { $('lr-body').innerHTML = `<p class="small muted">No run of this table is in ${esc(r.log || 'vpinball.log')}. Press Launch, then Refresh table info.</p>`; return; }
  const mine = run.windows.map(w => {
    const here = (SW.windows || []).filter(x => SW.now[x.id] === w.display).map(x => x.name);
    return `<li>${w.width}x${w.height} window on <b>${esc(shortName(w.display))}</b>${here.length === 1 ? ` (set for ${esc(here[0])})` : ''}</li>`; }).join('');
  const drew = Object.entries(run.drew).map(([w, who]) => `<li>${esc(nameOf(w))}: ${esc(who)}</li>`).join('');
  const list = (title, items, count) => items.length ? `<p class="small warn" style="margin:6px 0 0">${title}${count > items.length ? ` (${count}, the first ${items.length})` : ''}:</p><ul class="small">${items.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
  $('lr-body').innerHTML = `<p class="small">${esc(run.when)}</p><ul class="small">${mine || '<li>No window is reported</li>'}${drew}</ul>`
    + list('PuP files not found', run.missing, run.missing_count) + list('Empty PuP folders', run.empty, run.empty_count)
    + list('Plugin errors', run.errors, run.errors.length)
    + (run.sound ? '<p class="small warn">A sound device set in VPX was not found, so the default speakers were used.</p>' : '');
}
// the label in a screen's corner: how it differs from your screen defaults
function badge(s, what, inside) {
  if (!SW) return '';
  const on = (map, id) => Object.keys(map).filter(w => map[w] === id).sort().join();
  let kind = '';
  if (s.playfield) { if (inside.length) kind = 'changed'; }
  else if (on(what, s.id) !== on(SW.now, s.id)) kind = 'unsaved';
  else if (on(what, s.id) === on(SW.normal, s.id)) kind = '';  // as your screen defaults: no label
  else {  // swapped: what this screen shows came from a screen that now shows what this one had
    const mine = on(what, s.id), was = on(SW.normal, s.id);
    kind = SW.screens.some(o => o.id !== s.id && !o.playfield && mine && on(SW.normal, o.id) === mine && on(what, o.id) === was) ? 'swapped' : 'changed';
  }
  return kind ? `<span class="badge ${kind}">${{swapped: 'Swapped', changed: 'Changed', unsaved: 'Not saved'}[kind]}</span>` : '';
}
// one column per screen: the screen drawn to shape, then (for a table) what it shows and the files for it
function drawScreens() {
  const src = SW || SW_ALL;
  if (!src) return;
  const what = SW ? WANT : SW_ALL.normal;
  const onIt = id => Object.keys(what).find(w => what[w] === id) || '';
  const list = (map, id) => Object.keys(map).filter(w => map[w] === id).map(nameOf).join(', ') || 'Nothing';
  $('sw-caption').textContent = SW ? `Your screens, left to right, for ${SW.table}` + ''
    : 'Your screens, left to right, by default. Choose a table above to see what they show for it.';
  const pops = popperGroups();
  popperLegend(pops);
  $('sw-map').innerHTML = src.screens.map((s, i) => {
    const w = s.playfield ? '' : onIt(s.id), inside = SW ? (SW.embedded || []).filter(x => !what[x]) : [];
    const shows = s.playfield ? ['Playfield', ...inside.map(x => nameOf(x) + ' (inside)')].join(' + ') : w ? nameOf(w) : 'Nothing';
    let under = '';
    if (SW && !s.playfield) {
      const mode = Object.keys(SW.now).filter(x => SW.now[x] === s.id).map(x => SW.modes[x]).join(', ');
      under = `<select class="sw-win" data-i="${i}"><option value="">Nothing</option>${SW.windows.map(x => `<option value="${x.id}" ${w === x.id ? 'selected' : ''}>${esc(x.name)}</option>`).join('')}</select>
        ${list(SW.now, s.id) !== list(what, s.id) ? `<div class="small muted">Saved now: <b>${esc(list(SW.now, s.id))}</b>${mode ? ` (${esc(mode)})` : ''}</div>` : ''}`;
    }
    return `<div class="col" style="flex:${s.width || 1280} 1 210px"><div class="scr ${w || s.playfield ? '' : 'none'}" style="aspect-ratio:${s.width || 16}/${s.height || 9}">${popperBoxes(pops, s)}${badge(s, what, inside)}<b>${esc(shows)}</b><span class="small muted">${esc(shortName(s.id))}${s.width ? ` ${s.width}x${s.height}` : ''}</span></div>${under}</div>`; }).join('');
  popperNote();
  const off = src.windows.filter(x => !what[x.id] && !(SW && (SW.embedded || []).includes(x.id))).map(x => x.name);
  $('sw-off').textContent = off.length ? 'Off: ' + off.join(', ') : '';
  $('sw-state').innerHTML = !SW ? '' : SW.windows.some(x => (WANT[x.id] || '') !== (SW.now[x.id] || '')) ? '<span class="warn">Not saved yet.</span>'
    : SW.changed ? '<span class="warn">This table has its own screens.</span>' : '<span class="muted">This table uses your screen defaults.</span>';
  $('sw-map').querySelectorAll('.sw-win').forEach(sel => sel.onchange = () => {
    const id = SW.screens[Number(sel.dataset.i)].id, was = onIt(id), now = sel.value;
    const from = now ? WANT[now] || '' : '';
    if (was) WANT[was] = '';
    if (now) { WANT[now] = id; if (was && from) WANT[was] = from; }   // taking what another screen shows swaps the two
    drawScreens();
  });
  $('sw-buttons').style.display = SW ? '' : 'none';
  $('sw-undo').disabled = !(SW && SW.undo); $('sw-undo').title = SW && SW.undo ? 'Undo: ' + SW.undo : 'Nothing to undo';
  drawEditorHead();
}
async function screensFor(path, body) {
  const r = await api(path, body);
  if (path !== '/api/screens' && body && body.table) atOne(body.table); SW = r.state; WANT = {}; SW_ALL = SW_ALL || SW;
  SW.windows.forEach(w => WANT[w.id] = SW.now[w.id] || '');
  drawScreens(); await loadPopper(); await loadViews(); await loadLastRun(); await checkTable(); if (r.message) { banner(r.message, 'ok'); await refresh(); }
}
let NW = {};
function drawNormal() {
  const onIt = id => Object.keys(NW).find(w => NW[w] === id) || '';
  $('nm-screens').innerHTML = SW_ALL.screens.map((s, i) => s.playfield ? '' : `<div class="swrow"><div><b>${esc(shortName(s.id))}</b> <span class="small muted">${s.width ? `${s.width}x${s.height} ` : ''}${esc(s.id.slice(shortName(s.id).length).trim())}</span></div>
    <select class="nm-win" data-i="${i}"><option value="">Nothing</option>${SW_ALL.windows.map(x => `<option value="${x.id}" ${onIt(s.id) === x.id ? 'selected' : ''}>${esc(x.name)}</option>`).join('')}</select></div>`).join('');
  $('nm-screens').querySelectorAll('.nm-win').forEach(sel => sel.onchange = () => {
    const id = SW_ALL.screens[Number(sel.dataset.i)].id, was = onIt(id), now = sel.value, from = now ? NW[now] || '' : '';
    if (was) NW[was] = '';
    if (now) { NW[now] = id; if (was && from) NW[was] = from; }
    drawNormal();
  });
  $('nm-undo').disabled = !SW_ALL.undo;
}
function setNormal(state) { SW_ALL = state; NW = {}; (state.windows || []).forEach(w => NW[w.id] = state.normal[w.id] || ''); drawNormal(); }
const saveNormal = (path, body) => guard(async () => { const r = await api(path, body); setNormal(r.state); banner(r.message, 'ok'); if (SWT && SW) await screensFor('/api/screens', {table: SWT}); else drawScreens(); });
$('nm-save').onclick = () => { if (confirm('Save these as your screen defaults? VPinballX.ini is backed up first.')) saveNormal('/api/normal-apply', {want: NW}); };
$('nm-undo').onclick = () => saveNormal('/api/normal-undo', {});

// ---------- MediaLoop: what plays on each window of the table
let LP = null, LPW = {};
const LP_TIME = /^o?(|0|e|s|l[1-9]\d*|r\d+(\.\d+)?-\d+(\.\d+)?|\d+(\.\d+)?)$/;
function lpBad(v) {
  const s = String(v || '').replace(/\s+/g, '').toLowerCase();
  if (!LP_TIME.test(s)) return true;
  const r = s.replace(/^o/, '');
  if (r.startsWith('r')) { const [lo, hi] = r.slice(1).split('-').map(Number); return !(lo > 0 && hi >= lo); }
  return /^\d/.test(r) && r !== '0' && !(Number(r) > 0);
}
const lpDefault = w => `medias\\(${w}) *`;
async function loadLoop() {
  if (!SWT) { LP = null; $('lp-box').style.display = 'none'; return; }
  const r = await api('/api/loop', {table: SWT}); setLoop(r.loop);
}
function setLoop(l) {
  LP = l; LPW = {};
  for (const [w, x] of Object.entries(l.windows))
    LPW[w] = {mode: x.mode, back: x.mode === 'none' ? 'default' : x.mode, pattern: x.mode === 'pattern' ? x.spec : '', files: x.files.map(f => Object.assign({}, f)), shuffle: x.order === 'shuffle',
              fade: x.fade || '', fit: x.fit === 'contain' ? 'contain' : 'stretch', cover: !!x.raised};
  drawLoop();
}
async function lpFiles(w) {  // the files a pattern (or MediaLoop's default) gives, keeping the run times typed so far
  const x = LPW[w], pattern = x.mode === 'default' ? lpDefault(w) : x.pattern;
  if (x.mode !== 'default' && x.mode !== 'pattern') return;
  const r = await api('/api/loop-preview', {table: SWT, pattern});
  const old = x.files.map(f => f.seconds);
  x.files = r.files.map((f, i) => Object.assign(f, {seconds: old[i] || ''}));
  drawLoop();
}
function drawLoop() {
  if (!LP) { $('lp-box').style.display = 'none'; return; }
  $('lp-box').style.display = '';
  $('lp-off').innerHTML = LP.enabled ? '' : '<span class="warn">MediaLoop is not switched on (VPinballX.ini, or this table\'s .ini has Enable = 0): nothing here plays until it is. Setup has the button that switches it on.</span>';
  const screenOf = w => SW && SW.now && SW.now[w] ? ` <span class="small muted">on ${esc(shortName(SW.now[w]))}</span>` : '';
  $('lp-windows').innerHTML = ['Backglass', 'ScoreView', 'Topper'].map(w => {
    const info = LP.windows[w], x = LPW[w], rivals = info.rivals || [];
    const top = rivals[0];
    let who;
    if (x.mode === 'none') who = '<span class="muted">MediaLoop is off on this window for this table: whatever else the table has shows here.</span>';
    else if (info.left_to_nix && x.mode === 'default') who = `The table's own screen (${esc(info.own_nix)}) keeps this window. Pick files here to play them instead.`;
    else if (!x.files.length) {
      const pop = (LP.choices || []).filter(c => c.from === 'popper' && c.label.toLowerCase().includes(w === 'ScoreView' ? 'fulldmd' : w.toLowerCase()));
      who = pop.length ? `<span class="warn">Nothing for this in the table's medias folder.</span> Popper has ${esc(pop[0].label.replace(/^Popper /, ''))}${pop.length > 1 ? ` (+${pop.length - 1})` : ''}: choose <b>These files, in this order</b> and add it, or copy it in with the Media Editor.`
        : '<span class="warn">No video or picture is found for this: nothing would play.</span>';
    }
    else if (top && top.priority >= info.priority && !x.cover) who = `<span class="warn">${esc(top.what[0].toUpperCase() + top.what.slice(1))} (${top.priority}) draws this window, so this does not show.</span> Tick below to show it instead.`;
    else who = '<span class="ok">MediaLoop draws this window.</span>';
    const stayAt = x.files.findIndex(f => /^o?s$/i.test(String(f.seconds || '').replace(/\s+/g, '')));
    const list = x.mode === 'list';
    const rows = x.files.map((f, i) => `<tr class="${stayAt >= 0 && i > stayAt ? 'lp-after' : ''}" data-w="${w}" data-i="${i}"><td class="muted">${i + 1}</td><td>${esc(f.name || f.value)} <span class="muted small">${f.kind || ''}</span></td>
      <td><input type="text" class="lp-sec ${lpBad(f.seconds) ? 'bad' : ''}" data-w="${w}" data-i="${i}" value="${esc(f.seconds || '')}" placeholder="${f.kind === 'video' ? 'to its end' : 'picture time'}"></td>
      <td>${list ? `<button class="lp-up" data-w="${w}" data-i="${i}" ${i ? '' : 'disabled'}>▲</button><button class="lp-down" data-w="${w}" data-i="${i}" ${i < x.files.length - 1 ? '' : 'disabled'}>▼</button><button class="lp-del" data-w="${w}" data-i="${i}">✕</button>` : ''}</td></tr>`).join('');
    const add = list ? `<div class="row"><select class="lp-add" data-w="${w}"><option value="">Add a file ...</option>${(LP.choices || []).map(c => `<option value="${esc(c.value)}">${esc(c.label)}</option>`).join('')}</select>
      <input type="text" class="lp-path" data-w="${w}" placeholder="or a full path" style="min-width:260px"><button class="lp-addpath" data-w="${w}">Add</button></div>` : '';
    return `<div class="lpw"><h3><label class="ck" style="display:inline-flex;font-size:14px"><input type="checkbox" class="lp-on" data-w="${w}" ${x.mode === 'none' ? '' : 'checked'} title="Untick to switch MediaLoop off on this window for this table. Ticked does not mean it plays here: the line below says what happens."> Allow MediaLoop on the ${w === 'ScoreView' ? 'ScoreView (DMD / FullDMD)' : w} window</label>${screenOf(w)}</h3>
      <div class="small">${who}</div>
      ${x.mode === 'none' ? '' : `<div class="row"><select class="lp-mode" data-w="${w}">
        <option value="default" ${x.mode === 'default' ? 'selected' : ''}>MediaLoop's default: ${esc(lpDefault(w))}</option>
        <option value="pattern" ${x.mode === 'pattern' ? 'selected' : ''}>Every file matching a pattern</option>
        <option value="list" ${x.mode === 'list' ? 'selected' : ''}>These files, in this order</option></select>
        ${x.mode === 'pattern' ? `<input type="text" class="lp-pattern" data-w="${w}" value="${esc(x.pattern)}" placeholder="medias\\(ScoreView)*" style="min-width:260px">` : ''}</div>`}
      ${x.mode === 'none' ? '' : `${x.files.length ? `<table><thead><tr><th>#</th><th>File${x.shuffle ? ' (shuffled each round; once files first)' : ''}</th><th>Run time</th><th></th></tr></thead><tbody>${rows}</tbody></table>` : ''}${add}
      <div class="row small"><label class="ck"><input type="checkbox" class="lp-shuffle" data-w="${w}" ${x.shuffle ? 'checked' : ''}> Shuffle</label>
        <label class="ck">Fade <input type="number" class="lp-fade" data-w="${w}" min="0" max="10" step="0.1" value="${esc(x.fade)}" style="width:70px"> s</label>
        <label class="ck">Fit <select class="lp-fit" data-w="${w}"><option value="stretch" ${x.fit !== 'contain' ? 'selected' : ''}>Stretch to the window</option><option value="contain" ${x.fit === 'contain' ? 'selected' : ''}>Keep its shape</option></select></label></div>
      ${top && !(info.own_nix && x.mode === 'default') ? `<label class="ck small"><input type="checkbox" class="lp-cover" data-w="${w}" ${x.cover ? 'checked' : ''}> Show this instead of ${esc(info.own_nix && top.what.includes('.nix') ? `the table's own screen (${info.own_nix})` : top.what)} (MediaLoop's priority here goes to ${top.priority + 1} for this table)</label>` : ''}
      <div class="small warn lp-stay" data-w="${w}" style="${stayAt >= 0 && stayAt < x.files.length - 1 ? '' : 'display:none'}">A file set to S stays until the table ends: the ones after it never play.</div>`}</div>`;
  }).join('');
  const W = el => LPW[el.dataset.w];
  $('lp-windows').querySelectorAll('.lp-on').forEach(el => el.onchange = () => guard(async () => {
    const x = W(el);
    if (!el.checked) { if (x.mode !== 'none') x.back = x.mode; x.mode = 'none'; drawLoop(); return; }
    x.mode = x.back || 'default';
    if (x.mode === 'list') drawLoop(); else await lpFiles(el.dataset.w);
  }));
  $('lp-windows').querySelectorAll('.lp-mode').forEach(el => el.onchange = () => guard(async () => {
    const x = W(el), was = x.mode; x.mode = el.value;
    if (x.mode === 'pattern' && !x.pattern) x.pattern = lpDefault(el.dataset.w).replace(' *', '*');
    if (x.mode === 'list' && was !== 'list') { drawLoop(); return; }  // the files found so far become the list
    if (x.mode === 'none') { drawLoop(); return; }
    await lpFiles(el.dataset.w);
  }));
  let timer = null;
  $('lp-windows').querySelectorAll('.lp-pattern').forEach(el => el.oninput = () => { W(el).pattern = el.value; clearTimeout(timer); timer = setTimeout(() => guard(() => lpFiles(el.dataset.w)), 400); });
  // a run time changes only its own row and the S note: redrawing the list would take away the field being clicked next
  $('lp-windows').querySelectorAll('.lp-sec').forEach(el => el.oninput = () => {
    const x = W(el); x.files[Number(el.dataset.i)].seconds = el.value; el.classList.toggle('bad', lpBad(el.value));
    const stayAt = x.files.findIndex(f => /^o?s$/i.test(String(f.seconds || '').replace(/\s+/g, '')));
    $('lp-windows').querySelectorAll(`tr[data-w="${el.dataset.w}"]`).forEach(tr => tr.classList.toggle('lp-after', stayAt >= 0 && Number(tr.dataset.i) > stayAt));
    const note = $('lp-windows').querySelector(`.lp-stay[data-w="${el.dataset.w}"]`);
    if (note) note.style.display = stayAt >= 0 && stayAt < x.files.length - 1 ? '' : 'none';
  });
  $('lp-windows').querySelectorAll('.lp-shuffle').forEach(el => el.onchange = () => { W(el).shuffle = el.checked; drawLoop(); });
  $('lp-windows').querySelectorAll('.lp-fade').forEach(el => el.oninput = () => { W(el).fade = el.value; });
  $('lp-windows').querySelectorAll('.lp-fit').forEach(el => el.onchange = () => { W(el).fit = el.value; });
  $('lp-windows').querySelectorAll('.lp-cover').forEach(el => el.onchange = () => { W(el).cover = el.checked; drawLoop(); });
  const move = (el, d) => { const f = W(el).files, i = Number(el.dataset.i); [f[i], f[i + d]] = [f[i + d], f[i]]; drawLoop(); };
  $('lp-windows').querySelectorAll('.lp-up').forEach(el => el.onclick = () => move(el, -1));
  $('lp-windows').querySelectorAll('.lp-down').forEach(el => el.onclick = () => move(el, 1));
  $('lp-windows').querySelectorAll('.lp-del').forEach(el => el.onclick = () => { W(el).files.splice(Number(el.dataset.i), 1); drawLoop(); });
  const kindOf = v => /\.(mp4|mkv|webm|avi|mov|mpg|mpeg|m4v|f4v|wmv|flv)$/i.test(v) ? 'video' : 'picture';
  const addFile = (el, v) => { if (!v) return; W(el).files.push({value: v, name: v.split(/[\\/]/).pop(), kind: kindOf(v), seconds: ''}); drawLoop(); };
  $('lp-windows').querySelectorAll('.lp-add').forEach(el => el.onchange = () => addFile(el, el.value));
  $('lp-windows').querySelectorAll('.lp-addpath').forEach(el => el.onclick = () => addFile(el, $('lp-windows').querySelector(`.lp-path[data-w="${el.dataset.w}"]`).value.trim()));
}
$('lp-save').onclick = () => guard(async () => {
  const want = {};
  for (const [w, x] of Object.entries(LPW))
    want[w] = {mode: x.mode, pattern: x.pattern, files: x.mode === 'list' ? x.files.map(f => f.value) : [], seconds: x.files.map(f => f.seconds || ''),
               shuffle: x.shuffle, fade: x.fade, fit: x.fit, cover: x.cover};
  $('lp-busy').textContent = 'Saving ...';
  try {
    const r = await api('/api/loop-apply', {table: SWT, want}); setLoop(r.loop); atOne(SWT);
    await screensFor('/api/screens', {table: SWT}); banner(r.message, 'ok');  // what shows where, and Undo, as saved
  } finally { $('lp-busy').textContent = ''; }
});
$('lp-undo').onclick = () => guard(async () => { await screensFor('/api/screens-undo', {table: SWT}); await loadLoop(); });

// ---------- MediaLoop: which tables use it, and which could
async function pickTable(t) {  // as picking it at the top: the table's screens, media and MediaLoop settings
  SWT = t; hideTableHealth(); store.setItem('fitter-swap-table', t); $('sw-table').value = t;
  await screensFor('/api/screens', {table: t}); await loadLoop();
}

// ---------- Inspect: every table's status, filtered by status and kind, a row open for its details
let AT = null, AT_OPEN = new Set(), AT_TIMER = null;
let AT_STATUS = new Set((store.getItem('fitter-at-status') || 'problem,review').split(',').filter(Boolean));
let AT_KIND = new Set((store.getItem('fitter-at-kind') || '').split(',').filter(Boolean));
const AT_LABEL = {problem: 'Problem', review: 'Review', healthy: 'Healthy'};
// a row as the page shows it: the server's problems, and the media gaps for the front end chosen
const AT_KINDS = () => Object.assign({}, AT ? AT.kinds : {}, {menu: G.front === 'popper' ? 'Popper menu media' : 'VPX menu media', play: 'Playing media'});
// a screen that shows nothing (not the wheel) in the menu (key: the front end) or while playing
function blankItems(gr, key) {
  const out = [];
  ((gr && gr.views && gr.views.screens) || []).forEach(sc => (sc[key] || []).forEach(it => { if (it.label !== 'Wheel' && blState(gr, key, it) === 'bad') out.push({sc, it}); }));
  return out;
}
// the open gaps that are not a blank screen: other media that is missing (a loading video, a wheel, Popper's default ...)
function otherGaps(gr, part) {
  const key = part === 'menu' ? G.front : 'play', blank = new Set(blankItems(gr, key).map(x => blType(key, x.it)));
  return guOpenGaps(gr, part).filter(g => !blank.has(GU_KEY[g.label] || g.label));
}
function atLive(r) {
  const gr = guRow(r.table), menu = guOpenGaps(gr, 'menu').length, play = guOpenGaps(gr, 'play').length;
  const menuBlank = blankItems(gr, G.front).length, playBlank = blankItems(gr, 'play').length;
  const menuMiss = gr ? otherGaps(gr, 'menu').length : 0, playMiss = gr ? otherGaps(gr, 'play').length : 0;
  const kinds = [...r.kinds, ...(menu ? ['menu'] : []), ...(play ? ['play'] : [])];
  const status = r.status === 'problem' || menuBlank || playBlank ? 'problem' : r.status === 'review' || menu || play ? 'review' : 'healthy';
  const media = [menu ? `${G.front === 'popper' ? 'Popper' : 'VPX'} menu: ${menu} missing` : '', play ? `Playing: ${play} missing` : ''].filter(Boolean).join(' · ');
  const summary = [r.status === 'healthy' ? '' : r.summary, media].filter(Boolean).join(' · ') || 'All is fine.';
  return {r, status, kinds, summary, menu, play, menuBlank, playBlank, menuMiss, playMiss};
}
const atLiveRows = () => (AT ? AT.rows : []).map(atLive);
const atShown = () => atLiveRows().filter(x => (!AT_STATUS.size || AT_STATUS.has(x.status))
  && (!AT_KIND.size || x.kinds.some(k => AT_KIND.has(k)) || (x.status === 'healthy' && AT_STATUS.has('healthy')))
  && (!$('at-search').value.trim() || x.r.table.toLowerCase().includes($('at-search').value.trim().toLowerCase()))).map(x => x.r);
function atItems(r) {  // the problem items shown for a row: those of the kinds picked (all when none is, or only media kinds are)
  const picked = [...AT_KIND].filter(k => k !== 'menu' && k !== 'play');
  return r.items.filter(i => !picked.length || picked.includes(i.kind));
}
// what the screens are best set to (Inspect, Files and the Editor show it)
function recText() {
  return `<b>Recommended:</b> let VPX draw every monitor while a table plays (its B2S backglass, a PuP pack, the table's own screen or MediaLoop)${G.front === 'popper' ? ", and do not keep Popper's own screens on during play" : ''}. Then each screen has one owner, and MediaLoop lets you choose its files per table.`
    + (G.front === 'popper' && G.data && !G.data.popper_ok ? ' <span class="warn">PinUP Popper was not found: set its folder under Setup.</span>' : '');
}
function drawAll() {
  if (!AT) return;
  $('at-front').querySelectorAll('button[data-f]').forEach(b => b.classList.toggle('on', b.dataset.f === G.front));
  $('at-other-l').textContent = `Show ${G.front === 'popper' ? "VPX 10.9's menu" : "Popper's menu"} too`;
  $('at-rec').innerHTML = recText();
  const live = atLiveRows(), kinds = AT_KINDS(), n = st => live.filter(x => x.status === st).length;
  const pill = (set, key, label, count, cls) => `<button class="pill ${set.has(key) ? 'on' : ''} ${cls || ''}" data-k="${key}">${esc(label)} (${count})</button>`;
  $('at-status').innerHTML = '<span class="small muted">Show:</span> ' + ['problem', 'review', 'healthy'].map(st => pill(AT_STATUS, st, AT_LABEL[st], n(st), 'st-' + st)).join('');
  $('at-kinds').innerHTML = '<span class="small muted">Kind:</span> ' + Object.entries(kinds).map(([k, l]) => pill(AT_KIND, k, l, live.filter(x => x.kinds.includes(k)).length)).join('')
    + (AT_KIND.size ? ' <button class="small" id="at-kind-all">Every kind</button>' : '');
  const toggle = (set, key, store_key) => { set.has(key) ? set.delete(key) : set.add(key); store.setItem(store_key, [...set].join(',')); drawAll(); };
  $('at-status').querySelectorAll('button').forEach(b => b.onclick = () => toggle(AT_STATUS, b.dataset.k, 'fitter-at-status'));
  $('at-kinds').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => toggle(AT_KIND, b.dataset.k, 'fitter-at-kind'));
  if ($('at-kind-all')) $('at-kind-all').onclick = () => { AT_KIND.clear(); store.setItem('fitter-at-kind', ''); drawAll(); };
  const p = n('problem'), rv = n('review');
  $('at-sum').textContent = !live.length ? 'what needs fixing or a look' : p ? `${p} with a problem${rv ? `, ${rv} to review` : ''}` : rv ? `${rv} to review` : 'all healthy';
  $('at-sum').className = p ? 'n warn' : 'n';
  const shown = atShown(), menuName = G.front === 'popper' ? 'Popper menu' : 'VPX menu';
  const dot = st => `<span class="dot ${st}" title="${AT_LABEL[st]}"></span>`;
  const chip = (n, what, cls) => n ? `<span class="tag ${cls}">${n} ${what}</span>` : '';
  const prob = (r, k) => r.items.filter(i => i.kind === k && i.level === 'problem').length;
  $('at-head').innerHTML = `<tr><th style="width:24px"></th><th style="width:24px"><input type="checkbox" id="at-selpage" title="Select all shown"></th><th style="width:24px"></th><th>Table</th><th>Screens / Layout</th><th>MediaLoop settings</th><th>${menuName}</th><th>Playing</th><th></th></tr>`;
  $('at-rows').innerHTML = shown.map((r, pos) => {
    const x = atLive(r), open = AT_OPEN.has(r.table), items = atItems(r);
    let detail = '';
    if (open) {
      const line = (i, k) => `<div class="at-item"><span class="tag c-problem">Problem</span><span class="tag kind-${i.kind}">${esc(AT.kinds[i.kind] || i.kind)}</span>
        ${i.kind === 'screens' ? `<button class="small at-show" data-t="${esc(r.table)}" data-k="${k}">Show</button>` : ''}<span class="at-text">${esc(i.text)}</span></div>`;
      detail = `<tr class="at-detail"><td></td><td colspan="8">${items.map(i => line(i, r.items.indexOf(i))).join('')}
        <div class="small muted" style="margin:8px 0 2px">What shows where and when${G.data && G.data.running ? ' (checking the media ...)' : ''}</div><div style="overflow-x:auto"><table class="at-views" data-t="${esc(r.table)}"><tr><td class="muted small">Loading ...</td></tr></table></div>
        <div class="at-lines" data-t="${esc(r.table)}"></div>
</td></tr>`;
    }
    const sp = prob(r, 'screens'), mp = prob(r, 'medialoop');
    return `<tr class="at-row" data-t="${esc(r.table)}"><td><button class="small at-open" data-t="${esc(r.table)}" title="Details">${open ? '\u25BE' : '\u25B8'}</button></td>
      <td><input type="checkbox" class="at-sel" data-t="${esc(r.table)}" ${AT_SEL.has(r.table) ? 'checked' : ''}></td><td>${dot(x.status)}</td><td>${esc(r.table)}</td>
      <td>${chip(sp, sp > 1 ? 'problems' : 'problem', 'c-problem')}</td><td>${chip(mp, mp > 1 ? 'problems' : 'problem', 'c-problem')}</td>
      <td>${chip(x.menu, 'missing', 'c-missing')}</td><td>${chip(x.play, 'missing', 'c-missing')}</td><td>${pencilBtn('at-edit', r.table)}</td></tr>${detail}`;
  }).join('') || `<tr><td colspan="9" class="muted">${live.length ? 'No table matches the filters.' : 'Not checked yet.'}</td></tr>`;
  $('at-rows').querySelectorAll('.at-sel').forEach(c => c.onchange = () => { c.checked ? AT_SEL.add(c.dataset.t) : AT_SEL.delete(c.dataset.t); atSelNote(); });
  $('at-selpage').onchange = () => { shown.forEach(r => $('at-selpage').checked ? AT_SEL.add(r.table) : AT_SEL.delete(r.table)); drawAll(); };
  $('at-selpage').checked = shown.length > 0 && shown.every(r => AT_SEL.has(r.table));
  atSelNote();
  const row = t => AT.rows.find(r => r.table === t);
  $('at-rows').querySelectorAll('.at-open').forEach(b => b.onclick = () => { const was = AT_OPEN.has(b.dataset.t); AT_OPEN.clear(); if (!was) AT_OPEN.add(b.dataset.t); drawAll(); });
  $('at-rows').querySelectorAll('.at-edit').forEach(b => b.onclick = () => guard(async () => { showTab('table'); await pickTable(b.dataset.t); }));
  $('at-rows').querySelectorAll('.at-show').forEach(b => b.onclick = () => showProblem(row(b.dataset.t).items[Number(b.dataset.k)]));
  drawBlank();
  $('at-rows').querySelectorAll('.at-views').forEach(tb => guard(async () => {
    const t = tb.dataset.t, r = VIEWS[t] || (VIEWS[t] = await api('/api/views', {table: t})), v = inspectViews(t, r);
    tb.innerHTML = v.table;
    const lines = $('at-rows').querySelector(`.at-lines[data-t="${CSS.escape(t)}"]`); if (lines) lines.innerHTML = v.lines;
    const wire = root => {
      root.querySelectorAll('.gu-fix').forEach(b => b.onclick = () => guard(() => guFix(b.dataset.t, b.dataset.g)));
      root.querySelectorAll('.gu-fine').forEach(b => b.onclick = () => guard(async () => {
        guMerge((await api('/api/guide-fine', {table: b.dataset.t, id: b.dataset.g, fine: !!b.dataset.f})).rows); drawAll(); }));
    };
    wire(tb); if (lines) wire(lines);
  }));
}
const VIEWS = {};  // each opened table's What Shows Where & When, until it changes
async function loadAll(start) {
  if (!G.data || start) guard(() => loadGuide(!!start));
  if (start) Object.keys(VIEWS).forEach(k => delete VIEWS[k]);
  const r = Object.assign({rows: [], kinds: {}}, await api('/api/tables', {start: !!start})); AT = r;
  if (!r.running && !r.rows.length && !r.when && !start) return loadAll(true);  // never checked: check now
  drawAll();
  $('at-busy').textContent = r.running ? '' : r.error ? 'The check stopped: ' + r.error : r.when ? `Checked ${r.when}` : '';
  hdrBusy();
  $('at-again').disabled = r.running;
  clearTimeout(AT_TIMER);
  if (r.running) AT_TIMER = setTimeout(() => guard(() => loadAll(false)), 700);
}
async function atOne(t) {  // a table changed: its row, its media and its grid are checked again
  if (!t) return;
  delete VIEWS[t];
  try { AT = Object.assign({rows: [], kinds: {}}, await api('/api/tables-one', {table: t})); } catch (e) { /* the row is checked again next time */ }
  await guOne(t);
  if (CUR_TAB === 'all') drawAll();
  ovDraw(); inDraw(); statDraw();
}
// ---------- Fix selected: every fix the app can make for the tables ticked, listed first for approval
const AT_SEL = new Set((store.getItem('fitter-at-sel') || '').split('\n').filter(Boolean));
function atSelNote() {
  store.setItem('fitter-at-sel', [...AT_SEL].join('\n'));
  const n = (AT ? AT.rows : []).filter(r => AT_SEL.has(r.table)).length;
  $('at-fixsel').disabled = !n; $('at-selnote').textContent = n ? `${n} table(s) selected` : '';
}
function fxItems(sel = AT_SEL) {  // what Fix selected would do, one line each
  const out = [];
  let setup = false;
  for (const r of (AT ? AT.rows : []).filter(r => sel.has(r.table))) {
    r.items.filter(i => i.kind === 'screens' && i.fix).forEach(i => out.push({kind: 'screens', table: r.table, text: i.text, item: i}));
    for (const g of guOpenGaps(guRow(r.table))) {
      if (g.fix.action === 'copy') out.push({kind: 'gap', table: r.table, text: `${g.label}: ${guFixLabel(g.fix)}. ${g.text}`, fix: g.fix});
      else if (g.fix.action === 'priority') out.push({kind: 'gap', table: r.table, text: `${g.label}: put MediaLoop first. ${g.text}`, fix: g.fix});
      else if (g.fix.action === 'medialoop-setup') setup = true;
    }
  }
  if (setup) out.unshift({kind: 'setup', table: 'All tables', text: 'Switch MediaLoop on in VPinballX.ini and rank it above Nixie (backed up first).'});
  return out;
}
let FX = [];
function fxShow(tables, none) {
  $('fx-note').textContent = FX.length ? `For the ${tables} table(s) selected. Untick anything you do not want. Each file is backed up first, nothing is overwritten, and each table's Undo last change takes its change back. A file no side has yet is not on this list: add it in the Editor.` : none;
  $('fx-list').innerHTML = FX.map((x, i) => `${x.off && !(FX[i - 1] || {}).off ? `<div class="small muted" style="margin:10px 0 2px"><b>Optional:</b> also copy into ${x.to === 'popper' ? 'Popper' : 'VPX'}, in case you change front end later</div>` : ''}<label><input type="checkbox" class="fx-c" data-i="${i}" ${x.off ? '' : 'checked'}><span><b>${esc(x.table)}</b> ${esc(x.text)}</span></label>`).join('');
  $('fx-go').disabled = !FX.length; $('fx-busy').textContent = ''; $('fx').style.display = 'flex';
}
$('at-fixsel').onclick = () => { FX = fxItems(); fxShow((AT ? AT.rows : []).filter(r => AT_SEL.has(r.table)).length, 'Nothing the app can fix by itself for the tables selected. Missing media that no side has is added in the Editor.'); };
$('fx-cancel').onclick = () => { $('fx').style.display = 'none'; };
$('fx-go').onclick = () => guard(async () => {
  const pick = [...document.querySelectorAll('.fx-c')].filter(c => c.checked).map(c => FX[Number(c.dataset.i)]);
  if (!pick.length) { $('fx').style.display = 'none'; return; }
  $('fx').style.display = 'none'; say('fix', `Fixing ${pick.length} item(s) ...`);
  const said = [];
  try {
    if (pick.some(x => x.kind === 'setup')) { const r = await api('/api/medialoop-setup'); showMediaLoop(r.medialoop); said.push(r.message); }
    const hs = pick.filter(x => x.kind === 'screens').map(x => x.item);
    if (hs.length) { const r = await api('/api/health-fix', {items: hs}); said.push(r.message); }
    const gs = pick.filter(x => x.kind === 'gap').map(x => ({table: x.table, fix: x.fix}));
    if (gs.length) { const r = await api('/api/guide-fix', {items: gs}); guMerge(r.rows); said.push(r.message); r.touched.forEach(t => mgOne(t)); }
    const bulk = pick.filter(x => x.kind === 'bulk');
    for (const to of ['popper', 'vpx']) {
      const by = {};
      bulk.filter(x => x.to === to).forEach(x => (by[x.table] = by[x.table] || []).push(x.type));
      const items = Object.entries(by).map(([table, types]) => ({table, types}));
      if (items.length) { const r = await api('/api/media-bulk', {items, to}); MG = r; said.push(r.message); AT_DIRTY = true; }
    }
  } finally { say('fix', ''); }
  banner(said.join(' '), 'ok');
  if (CUR_TAB === 'media' || CUR_TAB === 'files') await loadMediaGrid(false); else await loadAll(true);
  if (CUR_TAB === 'overview' || CUR_TAB === 'inspect') await loadMediaGrid(false);
});
$('at-selall').onclick = () => { atShown().forEach(r => AT_SEL.add(r.table)); drawAll(); };
$('at-selnone').onclick = () => { AT_SEL.clear(); drawAll(); };
$('at-again').onclick = () => guard(() => loadAll(true));
$('at-search').oninput = () => drawAll();
$('pp-show').checked = store.getItem('fitter-popper') === '1';
$('vw-prio').checked = store.getItem('fitter-priorities') === '1';
$('vw-prio').onchange = () => { store.setItem('fitter-priorities', $('vw-prio').checked ? '1' : ''); drawEditor(); };
$('pp-show').onchange = () => { store.setItem('fitter-popper', $('pp-show').checked ? '1' : ''); drawScreens(); };
$('sw-refresh').onclick = () => guard(async () => {
  $('sw-refresh').disabled = true;
  try { await loadScreens(); banner(SWT ? `Read ${SWT} again.` : 'Read your screens again.', 'ok'); }
  finally { $('sw-refresh').disabled = false; }
});
// the chosen table's problems, listed under the picker
async function checkTable() {
  const name = SWT;
  if (!name) return;
  if ($('th-box').dataset.t !== name) { $('ed-healthy').style.display = $('th-box').style.display = 'none'; $('th-box').dataset.t = name; }
  const r = await api('/api/health', {table: name}), list = r.issues || [];
  if (name !== SWT) return;
  // no problems: a Healthy chip next to the name, and no Health card
  $('ed-healthy').style.display = list.length ? 'none' : ''; $('th-box').style.display = list.length ? '' : 'none';
  $('th-list').innerHTML = list.length ? '<table><tbody>' + list.map((x, i) => `<tr><td>${esc(x.text)}</td><td style="white-space:nowrap"><button class="th-show" data-i="${i}">Show</button> ${x.fix ? `<button class="th-fix primary" data-i="${i}">Fix</button>` : ''}</td></tr>`).join('') + '</tbody></table>'
    : `<p class="ok">No problems found for ${esc(SWT)}.</p>`;
  $('th-list').querySelectorAll('.th-show').forEach(b => b.onclick = () => showProblem(list[Number(b.dataset.i)]));
  $('th-list').querySelectorAll('.th-fix').forEach(b => b.onclick = () => fixHealth([list[Number(b.dataset.i)]]));
}
const hideTableHealth = () => { $('th-box').style.display = 'none'; $('th-list').innerHTML = ''; $('ed-healthy').style.display = 'none'; };
$('sw-health').onclick = () => guard(async () => {
  if (!SWT) { banner('Choose a table first.', 'warn'); return; }
  $('sw-health').disabled = true;
  try { await checkTable(); } finally { $('sw-health').disabled = false; }
});
$('sw-none').onclick = () => { hideTableHealth(); SWT = ''; SW = null; PP = null; $('lr-box').style.display = 'none'; $('vw-box').style.display = 'none'; LP = null; $('lp-box').style.display = 'none'; store.setItem('fitter-swap-table', ''); $('sw-table').value = ''; drawScreens(); loadScreens(); };
const loadScreens = () => guard(async () => {
  const r = await api('/api/screens', {}); setNormal(r.state);
  picker($('sw-table'), r.tables.map(t => ({v:t, t:t})), SWT, t => guard(async () => { SWT = t; hideTableHealth(); store.setItem('fitter-swap-table', t); await screensFor('/api/screens', {table: t}); guard(loadLoop); }));
  if (SWT && r.tables.includes(SWT)) { await screensFor('/api/screens', {table: SWT}); guard(loadLoop); } else { drawScreens(); await loadPopper(); await loadViews(); await loadLastRun(); }
});
const fixHealth = items => guard(async () => { const r = await api('/api/health-fix', {items}); banner(r.message, 'ok'); await refresh();
  for (const t of [...new Set(items.map(x => x.table))]) await atOne(t);
  if (SWT && SW) { await screensFor('/api/screens', {table: SWT}); await checkTable(); } });
// the screens, with the one a problem is about marked, and the window on it drawn to scale
let HM = null;
const closeProblem = () => { $('hm').style.display = 'none'; HM = null; };
function problemMap(x, st) {
  const playfield = st.screens.find(s => s.playfield), wins = x.windows && x.windows.length ? x.windows : ['ScoreView'];
  const name = w => (st.windows.find(v => v.id === w) || {name: w}).name;
  const known = id => st.screens.some(s => s.id === id);
  // where each window of the table really opens: a screen VPX does not know means the playfield
  const where = {}; Object.keys(st.now).forEach(w => where[w] = known(st.now[w]) ? st.now[w] : playfield && playfield.id);
  if (x.kind === 'legacy' || x.kind === 'embedded') wins.forEach(w => where[w] = playfield && playfield.id);
  const bad = wins.map(w => where[w]).filter(Boolean);
  $('hm-map').innerHTML = st.screens.map(s => {
    const on = Object.keys(where).filter(w => where[w] === s.id);
    const boxes = on.map(w => { const m = /window (\d+)x(\d+) at (-?\d+), (-?\d+)/.exec((st.modes || {})[w] || '');
      return m && s.width && x.kind === 'window' && wins.includes(w) ? `<div class="win" style="left:${100 * m[3] / s.width}%;top:${100 * m[4] / s.height}%;width:${100 * m[1] / s.width}%;height:${100 * m[2] / s.height}%"></div>` : ''; }).join('');
    const shows = [...(s.playfield ? ['Playfield'] : []), ...on.map(name)];
    return `<div class="scr ${bad.includes(s.id) ? 'bad' : shows.length ? '' : 'none'}" style="flex:${s.width || 1280} 1 0;aspect-ratio:${s.width || 16}/${s.height || 9}">${boxes}<b>${esc(shows.join(' + ') || 'Nothing')}</b><span class="small muted">${esc(shortName(s.id))}${s.width ? ` ${s.width}x${s.height}` : ''}</span></div>`; }).join('');
  const off = wins.filter(w => !where[w]).map(name);
  $('hm-note').textContent = `In red: the screen with the problem (${wins.map(name).join(', ')}).`
    + (x.kind === 'window' ? ' The dashed box is the window as it is now.' : '') + (off.length ? ` Switched off now: ${off.join(', ')}.` : '');
}
const showProblem = x => guard(async () => {
  const r = await api('/api/screens', {table: x.table}); HM = x;
  $('hm-title').textContent = x.table; $('hm-text').textContent = x.text;
  problemMap(x, r.state);
  $('hm-fix').style.display = x.fix && CUR_TAB !== 'all' ? '' : 'none';  // Inspect only shows; fixes are made in the Editor or with Fix selected
  $('hm-dmd').style.display = (x.windows || []).includes('ScoreView') ? '' : 'none';
  $('hm').style.display = 'flex';
});
$('hm-close').onclick = closeProblem;
$('hm').onclick = e => { if (e.target === $('hm')) closeProblem(); };
document.addEventListener('keydown', e => { if (e.key === 'Escape' && HM) closeProblem(); });
$('hm-fix').onclick = () => { const x = HM; closeProblem(); fixHealth([x]); };
$('hm-launch').onclick = () => guard(async () => { const r = await api('/api/launch', {tables: [HM.table]}); banner(r.message, 'ok'); });
$('hm-dmd').onclick = () => guard(async () => {
  const t = HM.table; closeProblem();
  if (!(BYNAME[t] && BYNAME[t].preview)) {  // not measured in this session: measure this table first
    banner(`Measuring ${t} ...`, '');
    await api('/api/scan', {settings: settingsFromPage(), only: [t], new: true});
    do { await new Promise(done => setTimeout(done, 700)); await refresh(); } while (S.job.running);
    banner('');
  }
  if (BYNAME[t] && BYNAME[t].preview) openModal(t);
  else banner((BYNAME[t] && BYNAME[t].note) || S.job.error || `${t} has no FullDMD media to place the DMD on.`, 'warn');
});
const loadChanges = () => guard(async () => {
  const r = await api('/api/changes');
  $('ch-rows').innerHTML = (r.changes || []).map(c => `<tr><td>${esc(c.table)}</td><td>${esc(c.what)} <span class="small muted">${esc(c.at)}</span></td><td><button class="cu" data-t="${esc(c.table)}">Undo</button></td></tr>`).join('')
    || '<tr><td class="muted">Nothing to undo.</td></tr>';
  $('ch-rows').querySelectorAll('.cu').forEach(b => b.onclick = () => guard(async () => { const x = await api('/api/screens-undo', {table: b.dataset.t}); banner(x.message, 'ok'); await refresh(); loadChanges(); }));
});
['sw-box', 'lp-box', 'lr-box'].forEach(id => { const k = 'fitter-open-' + id, v = store.getItem(k); if (v !== null) $(id).open = v === '1';
  $(id).addEventListener('toggle', () => store.setItem(k, $(id).open ? '1' : '0')); });
$('nm-box').addEventListener('toggle', () => store.setItem('fitter-open-nm', $('nm-box').open ? '1' : ''));
if (store.getItem('fitter-open-nm')) $('nm-box').open = true;
// ---------- Media Map: every table against every type, for the front end chosen (shared with Inspect)
let MG = null, MG_TIMER = null;
const MM_MAIN = ['Playfield', 'Backglass', 'ScoreView', 'Wheel'];
let MG_STATUS = new Set((store.getItem('fitter-mm-status') || 'blank,copy').split(',').filter(Boolean));
let MG_TYPE = new Set((store.getItem('fitter-mm-type') || MM_MAIN.join(',')).split(',').filter(Boolean));
const MG_SEL = new Set();
const MG_LABEL = {blank: 'Blank', copy: 'Can be copied', ok: 'Complete'};
const mgSide = () => G.front === 'popper' ? 'Popper' : 'VPX';
const mgOther = () => G.front === 'popper' ? 'VPX' : 'Popper';
// one cell for the front end: 'ok' its own file is there, 'copy' only the other side has it, 'blank' neither, '' no place for it
function mgState(r, c) {
  const vpx = c.vpx_files.length > 0 || !!c.b2s, pop = c.popper_files.length > 0;
  if (G.front === 'popper') return !r.known ? '' : pop ? 'ok' : c.vpx && vpx ? 'copy' : 'blank';
  return !c.vpx ? '' : vpx ? 'ok' : pop ? 'copy' : 'blank';
}
const mgCols = () => { const used = new Set(MG.rows.flatMap(r => r.cells.map(c => c.key))); return MG.columns.filter(c => used.has(c.key) && (G.front === 'popper' || c.vpx)); };
const mgCells = r => r.cells.filter(c => MG_TYPE.has(c.key) && (G.front === 'popper' || c.vpx));
const mgRowState = r => { const st = mgCells(r).map(c => mgState(r, c)); return st.includes('blank') ? 'blank' : st.includes('copy') ? 'copy' : st.includes('ok') ? 'ok' : 'na'; };  // na: Popper does not list it
const mgHas = (r, s) => s === 'ok' ? mgRowState(r) === 'ok' : mgCells(r).some(c => mgState(r, c) === s);
const mgShown = () => (MG ? MG.rows : []).filter(r => (!MG_STATUS.size || MG_STATUS.size === 3 || [...MG_STATUS].some(s => mgHas(r, s)))
  && (!$('mg-search').value.trim() || r.table.toLowerCase().includes($('mg-search').value.trim().toLowerCase())));
function mgCell(r, c, both) {
  const st = mgState(r, c), vpx = c.vpx_files.length > 0 || !!c.b2s, pop = c.popper_files.length > 0;
  const tip = [c.vpx ? `VPX 10.9: ${c.vpx_files.join(', ') || (c.b2s ? "the table's .directb2s" : '<blank>')}` : '', `Popper: ${c.popper_files.join(', ') || '<blank>'}`, 'Click to open in the Editor'].filter(Boolean).join('\n');
  const main = st === 'ok' ? `<span class="mm-ok">\u2713${G.front === 'vpx' && !c.vpx_files.length ? ' B2S' : ''}</span>` : st === 'copy' ? '<span class="mm-copy">copy</span>' : st === 'blank' ? '<span class="mm-blank">&lt;blank&gt;</span>' : '<span class="muted">-</span>';
  const sides = both ? `<span class="mm-side">10.9 ${c.vpx ? (vpx ? '\u2713' : '\u2013') : 'n/a'} \u00B7 Popper ${pop ? '\u2713' : '\u2013'}</span>` : '';
  return `<td class="mm" data-t="${esc(r.table)}" data-k="${esc(c.key)}" title="${esc(tip)}">${main}${sides}</td>`;
}
function mgSelNote() {
  const n = (MG ? MG.rows : []).filter(r => MG_SEL.has(r.table)).length;
  $('mg-fixsel').disabled = !n; $('mg-selnote').textContent = n ? `${n} table(s) selected` : '';
}
function drawMediaGrid() {
  if (!MG) return;
  const rows = MG.rows, cols = mgCols(), both = $('mg-both').checked;
  $('mg-front').querySelectorAll('button[data-f]').forEach(b => b.className = 'pill' + (b.dataset.f === G.front ? ' on' : ''));
  $('mg-popper').innerHTML = MG.popper ? '' : '<span class="warn">PinUP Popper was not found: set its folder under Setup.</span>';
  const pill = (set, key, label, count) => `<button class="pill ${set.has(key) ? 'on' : ''}" data-k="${esc(key)}">${esc(label)} (${count})</button>`;
  $('mg-status').innerHTML = '<span class="small muted">Show:</span> ' + ['blank', 'copy', 'ok'].map(k => pill(MG_STATUS, k, MG_LABEL[k], rows.filter(r => mgHas(r, k)).length)).join('');
  $('mg-types').innerHTML = '<span class="small muted">Type:</span> ' + cols.map(c => pill(MG_TYPE, c.key, c.key, rows.filter(r => r.cells.some(x => x.key === c.key && ['blank', 'copy'].includes(mgState(r, x)))).length)).join('')
    + ' <button class="small" id="mg-type-all">All types</button> <button class="small" id="mg-type-main">Main types</button>';
  const toggle = (set, key, store_key) => { set.has(key) ? set.delete(key) : set.add(key); store.setItem(store_key, [...set].join(',') || ' '); drawMediaGrid(); };
  $('mg-status').querySelectorAll('button').forEach(b => b.onclick = () => toggle(MG_STATUS, b.dataset.k, 'fitter-mm-status'));
  $('mg-types').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => toggle(MG_TYPE, b.dataset.k, 'fitter-mm-type'));
  const types = list => { MG_TYPE = new Set(list); store.setItem('fitter-mm-type', list.join(',')); drawMediaGrid(); };
  $('mg-type-all').onclick = () => types(cols.map(c => c.key));
  $('mg-type-main').onclick = () => types(MM_MAIN);
  const blank = rows.filter(r => mgHas(r, 'blank')).length, copy = rows.filter(r => mgHas(r, 'copy')).length;
  $('mg-sum').textContent = !rows.length ? "every table's media at a glance" : blank ? `${blank} with a blank` : copy ? `${copy} can be copied` : 'all complete';
  const shown = mgShown(), show = cols.filter(c => MG_TYPE.has(c.key));
  const name = {blank: 'Something is blank', copy: 'Something can be copied', ok: 'Complete', na: 'Popper does not list this table'}, dot = {blank: 'problem', copy: 'review', ok: 'healthy', na: ''};
  $('mg-head').innerHTML = `<tr><th class="mg-first"><input type="checkbox" id="mg-selpage" title="Select all shown"> Table</th>${show.map(c => `<th>${esc(c.key)}${c.vpx ? '' : '<small>Popper only</small>'}</th>`).join('')}</tr>`;
  $('mg-rows').innerHTML = shown.map(r => `<tr data-t="${esc(r.table)}"><td class="mg-first"><input type="checkbox" class="mg-sel" data-t="${esc(r.table)}" ${MG_SEL.has(r.table) ? 'checked' : ''}> <span class="dot ${dot[mgRowState(r)]}" title="${name[mgRowState(r)]}"></span> ${esc(r.table)}${G.front === 'popper' && !r.known ? ' <span class="small muted" title="Popper has no entry for this table\'s .vpx">not in Popper</span>' : ''}${pencilBtn('mg-edit', r.table)}</td>`
    + show.map(c => { const x = r.cells.find(y => y.key === c.key); return x ? mgCell(r, x, both) : '<td></td>'; }).join('') + '</tr>').join('')
    || `<tr><td colspan="${show.length + 1}" class="muted">${rows.length ? 'No table matches the filters.' : 'Not checked yet.'}</td></tr>`;
  $('mg-selpage').checked = shown.length > 0 && shown.every(r => MG_SEL.has(r.table));
  $('mg-selpage').onchange = () => { shown.forEach(r => $('mg-selpage').checked ? MG_SEL.add(r.table) : MG_SEL.delete(r.table)); drawMediaGrid(); };
  $('mg-rows').querySelectorAll('.mg-sel').forEach(c => c.onchange = () => { c.checked ? MG_SEL.add(c.dataset.t) : MG_SEL.delete(c.dataset.t); mgSelNote(); });
  $('mg-rows').querySelectorAll('.mg-edit').forEach(b => b.onclick = () => openMediaEditor(b.dataset.t, 'media'));
  $('mg-rows').querySelectorAll('td.mm').forEach(td => td.onclick = () => openMediaEditor(td.dataset.t, 'media', td.dataset.k));
  mgSelNote();
}
async function loadMediaGrid(start) {
  const r = await api('/api/media-grid', {start: !!start}); MG = r;
  if (!r.running && !r.rows.length && !r.when && !start) return loadMediaGrid(true);  // never checked: check now
  drawMediaGrid();
  ovDraw(); inDraw(); flDraw(); statDraw();
  $('mg-busy').textContent = r.running ? '' : r.error ? 'The check stopped: ' + r.error : r.when ? `Checked ${r.when}` : '';
  hdrBusy();
  $('mg-again').disabled = r.running;
  clearTimeout(MG_TIMER);
  if (r.running) MG_TIMER = setTimeout(() => guard(() => loadMediaGrid(false)), 700);
}
async function mgOne(t) {  // a table's media changed: its row is checked again
  if (!t || !MG) return;
  try { MG = Object.assign({}, MG, await api('/api/media-grid-one', {table: t})); if (CUR_TAB === 'media') drawMediaGrid(); ovDraw(); inDraw(); flDraw(); statDraw(); } catch (e) { /* checked again next time */ }
}
// what is running, in the status bar under the page buttons: a check, an update, a copy
const BUSY = {};  // a one-off job: key -> text
function say(key, text) { text ? BUSY[key] = text : delete BUSY[key]; hdrBusy(); }
function statDraw() {  // Inspect's counts (a blank screen is a Problem, other missing media a Review) and Files', under the page buttons
  const bar = $('statbar'), live = AT ? atLiveRows() : [], n = st => live.filter(x => x.status === st).length;
  const p = n('problem'), rv = n('review'), h = n('healthy'), rows = MG && MG.rows ? MG.rows : [];
  const b = (cls, text, tip, go) => `<button class="st ${cls}" data-go="${go}" title="${esc(tip)}">${esc(text)}</button>`;
  const busy = (AT && AT.running) || (G.data && G.data.running) || (MG && MG.running);
  bar.className = !live.length ? '' : p ? 's-problem' : rv ? 's-review' : 's-ok';
  bar.innerHTML = '<span class="sg"><b>Inspect</b>' + (live.length
      ? b('p', `${p} problem${p === 1 ? '' : 's'}`, 'A screen that shows nothing, or a screens or MediaLoop problem: needs attention', 'in:problem')
      + b('r', `${rv} to review`, 'Other media is missing (a loading video, a wheel ...) or something needs a look', 'in:review') + b('h', `${h} healthy`, 'Nothing to do', 'in:healthy')
      : '<span class="muted">checking ...</span>') + '</span>'
    + (rows.length ? `<span class="sg"><b>Files</b>${b('', `${rows.filter(r => mgHas(r, 'blank')).length} with a blank`, 'A type neither side has a file for (the types shown on Files)', 'fl:blank')}${b('', `${rows.filter(r => mgHas(r, 'copy')).length} can be copied`, 'A type only the other side has', 'fl:copy')}</span>` : '')
    + (busy && live.length ? '<span class="muted small">still checking ...</span>' : '');
  bar.querySelectorAll('button[data-go]').forEach(x => x.onclick = () => {
    const [w, v] = x.dataset.go.split(':');
    if (w === 'in') { IN_STATUS.clear(); IN_STATUS.add(v); IN.page = 0; showTab('inspect'); inDraw(); }
    else { MG_STATUS = new Set([v]); store.setItem('fitter-mm-status', v); FL.page = 0; showTab('files'); flDraw(); }
  });
}
function hdrBusy() {
  statDraw();
  const jobs = [[AT, 'Checking tables'], [G.data, 'Checking media'], [MG, 'Checking the Media Map']].filter(x => x[0] && x[0].running)
    .map(([x, what]) => ({text: `${what}: ${x.n || 0} of ${x.total || '?'}${x.table ? ' (' + x.table + ')' : ''}`, f: x.total ? (x.n || 0) / x.total : -1}))
    .concat(Object.values(BUSY).map(text => ({text, f: -1})));
  const bar = $('jobbar');
  if (!jobs.length) { if (bar.innerHTML) bar.innerHTML = ''; bar.dataset.n = ''; return; }
  if (bar.dataset.n !== '1') { bar.innerHTML = '<span class="spin"></span><span id="jt"></span><progress id="jp"></progress>'; bar.dataset.n = '1'; }
  $('jt').textContent = jobs.map(j => j.text).join(' \u00B7 ');
  const known = jobs.filter(j => j.f >= 0);
  if (known.length === jobs.length) $('jp').value = known.reduce((a, j) => a + j.f, 0) / known.length; else $('jp').removeAttribute('value');
}
// ---------- Inspect's media check, for the front end chosen at the top (fitter_guide): the menu, then playing
const G = {data: null, front: ['popper', 'vpx'].includes(store.getItem('fitter-guide-front')) ? store.getItem('fitter-guide-front') : 'popper'};
let GU_TIMER = null;
const GU_FRONT = {popper: 'PinUP Popper', vpx: "VPX 10.9's own front end"};
const guRow = t => (G.data ? G.data.rows : []).find(r => r.table === t);
const guMenu = (r, front) => !r ? [] : (front || G.front) === 'popper' ? (r.known ? r.popper_menu.gaps : []) : r.vpx_menu.gaps;
const guAll = (r, front) => r ? [...guMenu(r, front), ...r.play.gaps] : [];
const guOpenGaps = (r, part) => !r ? [] : (part === 'menu' ? guMenu(r) : part === 'play' ? r.play.gaps : guAll(r)).filter(g => !g.fine);
const guFixLabel = f => f.action === 'copy' ? 'Copy to ' + (f.to === 'popper' ? 'Popper' : '10.9') : f.action === 'media-editor' ? 'Edit media'
  : f.action === 'editor' ? 'Open in Editor' : f.action === 'medialoop-setup' ? 'Set up MediaLoop' : f.action === 'priority' ? 'Put MediaLoop first' : '';
function guMerge(rows) {
  if (!G.data) return;
  rows.forEach(n => { const i = G.data.rows.findIndex(r => r.table === n.table); if (i >= 0) G.data.rows[i] = n; else G.data.rows.push(n); });
}
async function loadGuide(start) {
  const r = await api('/api/guide', {start: !!start}); G.data = r; hdrBusy();
  if (!r.running && !r.rows.length && !r.when && !start) return loadGuide(true);  // never checked: check now
  if (CUR_TAB === 'all') drawAll();
  ovDraw(); inDraw(); statDraw();
  clearTimeout(GU_TIMER);
  if (r.running) GU_TIMER = setTimeout(() => guard(() => loadGuide(false)), 700);
}
async function guOne(t) {  // a table changed: its media check is done again
  if (!t || !G.data) return;
  try { guMerge((await api('/api/guide-one', {table: t})).rows); } catch (e) { /* checked again next time */ }
}
// the gap a cell of the What Shows Where & When grid stands for
const GU_VPX = {Playfield: 'Playfield', Backglass: 'Backglass', FullDMD: 'ScoreView', Topper: 'Topper'};
function guMatch(key, item, gaps) {
  if (key === 'popper') return gaps.find(g => g.id.startsWith('popper:') && (item.label === 'Wheel' ? g.label === 'Wheel' : g.label === item.role));
  if (key === 'vpx') return gaps.find(g => g.id === 'vpx:' + (item.label === 'Wheel' ? 'Wheel' : GU_VPX[item.role] || '-'));
  if (key === 'play') return gaps.find(g => g.id === 'play:' + (GU_VPX[item.role] || '-'));
}
function guButtons(t, g) {
  const label = guFixLabel(g.fix || {});
  return `${label && !g.fine ? `<button class="small ${g.fix.action === 'copy' ? 'primary ' : ''}gu-fix" data-t="${esc(t)}" data-g="${esc(g.id)}">${esc(label)}</button> ` : ''}`
    + `<button class="small gu-fine" data-t="${esc(t)}" data-g="${esc(g.id)}" data-f="${g.fine ? '' : '1'}">${g.fine ? 'Stop ignoring' : 'Ignore'}</button>`;
}
function guChip(g) {
  return g.fine ? '<span class="tag label">Ignored</span>' : g.state === 'default' ? '<span class="tag default">Default media</span>' : '<span class="tag blank">Missing</span>';
}
// the grid for one table, with the gaps in their cells: the menu of the front end chosen (both, with the toggle), then playing
function inspectViews(t, r, show = $('at-other').checked) {
  const gr = guRow(t), other = G.front === 'popper' ? 'vpx' : 'popper';
  const gapsOf = key => !gr ? [] : key === 'popper' ? guMenu(gr, 'popper') : key === 'vpx' ? guMenu(gr, 'vpx') : gr.play.gaps;
  const keys = [[G.front, G.front === 'popper' ? 'Popper menu' : 'VPX menu'], ...(show ? [[other, other === 'popper' ? 'Popper menu' : 'VPX menu']] : []), ['play', 'Playing']]
    .filter(x => x[0] !== 'popper' || r.popper);
  const used = new Set(), list = r.screens || [];
  const cell = (s, key) => {
    const items = s[key] || [], gaps = gapsOf(key);
    return (items.length ? items : [{role: '', text: '', tag: 'blank', title: 'Nothing is set for this screen'}]).map(i => {
      const g = guMatch(key, i, gaps), otherRole = i.role && !s.roles.includes(i.role);
      if (g) used.add(key + '|' + g.id);
      const tag = g ? guChip(g) : i.tag ? `<span class="tag ${i.tag}">${{blank: 'Blank', default: 'Default media'}[i.tag]}</span>` : '';
      return `<div class="vw" ${i.path ? `data-hv="${esc(i.path)}" data-hvn="${esc(i.text)}" draggable="true" data-dgt="${esc(t)}" data-path="${esc(i.path)}" data-nm="${esc(i.text)}"` : ''} title="${esc(g ? g.text : i.title)}">${otherRole ? `<span class="tag other">${esc(i.role)}</span> ` : ''}${tag} ${i.label ? `<span class="tag label">${esc(i.label)}</span> ` : ''}${esc(i.text)}`
        + `${i.file ? `<div class="small muted">${esc(i.file)}</div>` : ''}</div>`;
    }).join('');
  };
  const head = `<tr><th></th>${list.map(s => `<th>${esc(s.roles.join(' + ') || 'Not used')}<div class="small muted">${esc(shortName(s.id))}</div></th>`).join('')}</tr>`;
  const body = keys.map(([key, label]) => `<tr class="${key === other ? 'gu-other' : ''}"><th>${label}</th>${list.map(s => `<td data-dz="gr" data-dt="${esc(t)}" data-dc="${esc(s.id)}" data-dk="${key}">${cell(s, key)}</td>`).join('')}</tr>`).join('');
  // gaps with no cell of their own: Popper's Loading video, a missing playfield preview, a screen not on a monitor
  const rest = keys.flatMap(([key, label]) => gapsOf(key).filter(g => !used.has(key + '|' + g.id)).map(g => ({key, label, g})));
  const lines = rest.map(x => `<div class="at-item ${x.g.fine ? 'fine' : ''}"><span class="tag kind-medias">${esc(x.label)}: ${esc(x.g.label)}</span>${guChip(x.g)}<span class="at-text">${esc(x.g.text)}</span></div>`).join('');
  return {table: head + body, lines};
}
async function guFix(t, id) {
  const g = guAll(guRow(t), G.front).concat(guAll(guRow(t), G.front === 'popper' ? 'vpx' : 'popper')).find(x => x.id === id);
  if (!g) return;
  const f = g.fix;
  if (f.action === 'copy') {
    const r = await api('/api/guide-fix', {items: [{table: t, fix: f}]}); guMerge(r.rows); banner(r.message, 'ok'); mgOne(t); await atOne(t); return;
  }
  if (f.action === 'media-editor') return openMediaEditor(t, 'inspect', GU_KEY[g.label] || g.label);
  if (f.action === 'editor') { showTab('table'); await pickTable(t); return; }
  if (f.action === 'medialoop-setup' && confirm('Switch MediaLoop on in VPinballX.ini and rank it above Nixie? The file is backed up first.')) {
    await mediaLoop('/api/medialoop-setup'); await loadGuide(true);
  }
}
const GU_KEY = {FullDMD: 'ScoreView', 'FullDMD (ScoreView)': 'ScoreView', 'Playfield preview': 'Playfield', 'Game Select': 'Wheel'};  // a gap's label -> the Media Editor's row
$('at-front').querySelectorAll('button[data-f]').forEach(b => b.onclick = () => { G.front = b.dataset.f; store.setItem('fitter-guide-front', G.front); drawAll(); });
$('at-other').checked = store.getItem('fitter-at-other') === '1';
$('at-other').onchange = () => { store.setItem('fitter-at-other', $('at-other').checked ? '1' : ''); drawAll(); };
// ---------- Blank screens: only the tables with a screen that shows nothing, every screen in the menu and while playing
let BL = false, BL_SEL = null, BL_FILE = null;  // the view is on; the screen chosen to fix {t, key, col, i}; the file to save
const BL_TYPE = {Playfield: 'Playfield', Backglass: 'Backglass', FullDMD: 'ScoreView', Topper: 'Topper', DMD: 'DMD', Other1: 'Other1', Other2: 'Other2'};
function blType(key, it) { return it.label === 'Wheel' ? 'Wheel' : BL_TYPE[it.role] || ''; }
// where a file for this screen is saved: playing into medias only; a menu into Popper and medias (in case of the other front end later)
function blTargets(gr, key, type) {
  if (!type) return [];
  const vpxOk = ['Playfield', 'Backglass', 'ScoreView', 'Topper', 'Wheel'].includes(type), popOk = gr && gr.known && G.data && G.data.popper_ok;
  if (key === 'play') return vpxOk ? [{side: 'vpx', key: type}] : [];
  return [...(popOk ? [{side: 'popper', key: type}] : []), ...(vpxOk ? [{side: 'vpx', key: type}] : [])];
}
function blState(gr, key, it) {  // 'bad' (nothing), 'def' (Popper's default), or '' (it shows something)
  if (key === 'popper' && !gr.known) return '';  // Popper does not list the table: its menu never shows it
  if (it.label === 'Popper, kept on') return '';  // not VPX's screen while playing: said in words, not a gap here
  const gaps = key === 'play' ? gr.play.gaps : guMenu(gr, key);
  const g = guMatch(key, it, gaps);
  if (g && g.fine) return '';
  if (it.tag === 'default' || (g && g.state === 'default')) return 'def';
  if (it.tag === 'blank' || g) return 'bad';
  return '';
}
function blRows() {
  return ((G.data && G.data.rows) || []).filter(gr => ((gr.views && gr.views.screens) || []).some(sc => [G.front, 'play'].some(key => (sc[key] || []).some(it => blState(gr, key, it)))))
    .filter(gr => !$('at-search').value.trim() || gr.table.toLowerCase().includes($('at-search').value.trim().toLowerCase()));
}
function blText(gr, key, it, st) {
  if (st === 'def') return '<popper default>';
  if (st === 'bad') return key === 'play' && it.role === 'FullDMD' && it.text ? '<live DMD only>' : '<blank>';
  if (it.label === 'Popper, kept on') return 'Popper keeps its screen on: turn that off in Popper';
  return it.text || '-';
}
function drawBlank() {
  $('at-table').style.display = BL ? 'none' : ''; $('bl-wrap').style.display = BL ? '' : 'none';
  $('at-blank').className = 'pill' + (BL ? ' on' : '');
  const rows = blRows();
  $('at-blank').textContent = `Blank screens${G.data && !G.data.running ? ` (${rows.length})` : ''}`;
  $('at-blank-note').textContent = BL ? `Tables with a screen that shows nothing in ${G.front === 'popper' ? "Popper's menu" : "VPX's menu"} or while playing. Click a red or amber entry to fix it in the Editor.` : '';
  if (!BL) return;
  blTable(rows, $('bl-head'), $('bl-rows'), 'inspect', t => { BL = false; AT_OPEN.clear(); AT_OPEN.add(t); drawAll();
    const tr = $('at-rows').querySelector(`.at-row[data-t="${CSS.escape(t)}"]`); if (tr) tr.scrollIntoView({block: 'start'}); });
}
function blTable(rows, head, body, from, openRow, opt = {}) {  // every screen of every table given, in the menu and while playing
  // opt.other: also the other front end's menu; opt.tweaks: colours per screen, no Playing under the playfield, no Table heading, a picture on hover
  const first = rows.find(r => r.views && (r.views.screens || []).length), cols = first ? first.views.screens : [];
  const other = opt.other ? (G.front === 'popper' ? 'vpx' : 'popper') : '';
  const keysOf = c => [G.front, ...(other ? [other] : []), ...(opt.tweaks && c.roles.includes('Playfield') ? [] : ['play'])];
  const label = k => k === 'play' ? 'Playing' : k === 'popper' ? 'Popper menu' : 'VPX menu';
  const sc = c => opt.tweaks ? ` class="sc-${esc(c.roles[0] || 'none')}"` : '';
  head.innerHTML = `<tr><th rowspan="2"${opt.tweaks ? ' aria-label="Table"' : ''}>${opt.tweaks ? '' : 'Table'}</th>${cols.map(c => `<th colspan="${keysOf(c).length}"${sc(c)}>${esc(c.roles.join(' + ') || 'Not used')}<div class="small muted">${esc(shortName(c.id))}</div></th>`).join('')}</tr>`
    + `<tr>${cols.map(c => keysOf(c).map(k => `<th${sc(c)}>${label(k)}</th>`).join('')).join('')}</tr>`;
  body.innerHTML = rows.map(gr => {
    const cells = cols.map(c => {
      const sc = ((gr.views && gr.views.screens) || []).find(x => x.id === c.id) || {[G.front]: [], play: []};
      return keysOf(c).map(key => {
        if (key === 'popper' && !gr.known) return '<td><span class="muted small">not in Popper</span></td>';
        // a monitor where nothing is set at all shows nothing: a blank of the monitor's own kind
        const items = sc[key] && sc[key].length ? sc[key] : (sc.roles || []).slice(0, 1).map(role => ({role, text: '', tag: 'blank', title: 'Nothing is set for this screen'}));
        if (!(sc[key] && sc[key].length)) sc[key] = items;
        const html = items.map((it, i) => {
          const st = blState(gr, key, it);
          const label = it.label && it.label !== 'Popper, kept on' ? `<span class="tag label">${esc(it.label)}</span> ` : it.role && !sc.roles.includes(it.role) ? `<span class="tag other">${esc(it.role)}</span> ` : '';
          return `<span class="bl-it ${st}" ${st ? `data-t="${esc(gr.table)}" data-c="${esc(c.id)}" data-k="${key}" data-i="${i}"` : ''} ${opt.tweaks && it.path ? `data-path="${esc(it.path)}" draggable="true" data-dgt="${esc(gr.table)}" data-nm="${esc(it.text)}"` : ''} title="${esc(it.title || it.file || it.text)}">${label}${esc(blText(gr, key, it, st))}</span>`;
        }).join('') || '<span class="muted small">-</span>';
        const bad = items.some(it => blState(gr, key, it));
        return `<td class="${[bad ? 'bl-bad' : '', opt.tweaks ? 'sc-' + (c.roles[0] || 'none') : ''].filter(Boolean).join(' ')}" ${opt.tweaks ? `data-dz="gr" data-dt="${esc(gr.table)}" data-dc="${esc(c.id)}" data-dk="${key}"` : ''}>${html}</td>`;
      }).join('');
    }).join('');
    return `<tr><td class="bl-name"><a href="#t=${encodeURIComponent(gr.table)}" class="bl-open" data-t="${esc(gr.table)}">${esc(gr.table)}</a></td>${cells}</tr>`

  }).join('') || `<tr><td colspan="${1 + cols.reduce((n, c) => n + keysOf(c).length, 0)}" class="muted">${G.data && G.data.running ? 'Checking ...' : 'No table has a blank screen.'}</td></tr>`;
  body.querySelectorAll('.bl-it[data-t]').forEach(x => x.onclick = () => {
    const gr = guRow(x.dataset.t), sc = ((gr.views && gr.views.screens) || []).find(y => y.id === x.dataset.c), it = sc && sc[x.dataset.k][Number(x.dataset.i)];
    guard(() => openMediaEditor(x.dataset.t, from, it ? blType(x.dataset.k, it) : '')); });
  body.querySelectorAll('.bl-open').forEach(a => a.onclick = e => { e.preventDefault(); openRow(a.dataset.t); });
  if (opt.tweaks) body.querySelectorAll('.bl-it[data-path]').forEach(x => { x.onmouseenter = () => pvShow(x.dataset.path, x.textContent); x.onmouseleave = pvHide; });
}
$('at-blank').onclick = () => { BL = !BL; BL_SEL = null; store.setItem('fitter-at-blank', BL ? '1' : ''); drawBlank(); };
BL = store.getItem('fitter-at-blank') === '1';
// Media Map, Fix selected: copy into your front end what only the other side has (ticked tables, types shown), after approval
$('mg-selall').onclick = () => { mgShown().forEach(r => MG_SEL.add(r.table)); drawMediaGrid(); };
$('mg-selnone').onclick = () => { MG_SEL.clear(); drawMediaGrid(); };
$('mg-fixsel').onclick = () => {
  FX = [];
  const to = G.front === 'popper' ? 'popper' : 'vpx';
  for (const r of (MG ? MG.rows : []).filter(r => MG_SEL.has(r.table)))
    for (const c of mgCells(r)) if (mgState(r, c) === 'copy')
      FX.push({kind: 'bulk', table: r.table, type: c.key, to, text: `${c.key}: copy from ${mgOther()} to ${mgSide()}`});
  fxShow(new Set((MG ? MG.rows : []).filter(r => MG_SEL.has(r.table)).map(r => r.table)).size,
    `Nothing to copy into ${mgSide()} for the tables and types selected. A <blank> has no file on either side: add one in the Editor.`);
};
$('mg-front').querySelectorAll('button[data-f]').forEach(b => b.onclick = () => { G.front = b.dataset.f; store.setItem('fitter-guide-front', G.front); drawMediaGrid(); });
$('mg-both').checked = store.getItem('fitter-mm-both') === '1';
$('mg-both').onchange = () => { store.setItem('fitter-mm-both', $('mg-both').checked ? '1' : ''); drawMediaGrid(); };
let AT_DIRTY = false;
$('mg-again').onclick = () => guard(() => loadMediaGrid(true));
$('mg-search').oninput = () => drawMediaGrid();
// ---------- Media Editor: one table, a panel for each front end, preview and copy
let ME = null, ME_TABLES = null, ME_FROM = '', ME_SCROLL = 0, ME_BUSY = false;
const ME_SEL = {}, ME_OPEN = {}, ME_AS = {}, ME_REPL = {};  // the selected file per panel, the file shown big, the "as" choice, the Replace tick
const ME_PLAYS = {image: ['.png', '.apng', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'], video: ['.mp4', '.m4v', '.webm', '.mov'], audio: ['.mp3', '.ogg', '.wav', '.flac', '.m4a']};
const meUrl = p => '/media?t=' + encodeURIComponent(TOKEN) + '&p=' + encodeURIComponent(p);
const meSize = n => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B';
const meExt = f => { const m = /\.[^.\\/]+$/.exec(f.path || ''); return m ? m[0].toLowerCase() : ''; };
const meSel = (b, side) => { const files = side === 'vpx' ? b.vpx_files : b.popper_files; return files.find(f => f.path === ME_SEL[b.key + ':' + side]) || files[0] || null; };
const meState = {both: ['healthy', 'on both sides'], one: ['review', 'one side only'], none: ['problem', 'none on either side']};
function meAsOptions(b, destSide) {
  const opts = destSide === 'vpx' ? ME.vpx_types.map(t => ({key: t, label: '(' + t + ')'})) : ME.popper_types;
  const pair = destSide === 'vpx' ? b.vpx : b.key;  // the type this column pairs with ('' for a Popper-only folder: the user chooses)
  const cur = ME_AS[b.key + ':' + destSide] || (opts.some(o => o.key === pair) ? pair : '');
  return {opts, cur};
}
function meDup(b, f) {  // the same picture in another box of this table: named, so it is not looked at twice
  if (!ME || !f.id) return '';
  const out = [];
  ME.blocks.forEach(o => [['vpx', o.vpx_files], ['popper', o.popper_files]].forEach(([s, list]) => list.forEach(g => {
    if (g.id === f.id && g.path !== f.path) out.push((s === 'vpx' ? 'VPX' : 'Popper') + (o.key === b.key ? '' : ' ' + o.key)); })));
  return out.length ? ` <span class="fl-same" title="The same picture as ${esc(out.join(', '))}">= ${esc(out[0])}${out.length > 1 ? ' +' + (out.length - 1) : ''}</span>` : '';
}
function mePanel(b, side) {  // one side's box: its files (click to see one), Open folder, and a place to drop or browse a new file
  const here = side === 'vpx', files = here ? b.vpx_files : b.popper_files, sel = meSel(b, side);
  const type = here ? b.vpx : b.key, can = here ? !!b.vpx : b.target.ok;
  const head = here ? `<b>VPX 10.9</b> <span class="muted small">${b.vpx ? 'medias\\(' + esc(b.vpx) + ')' : 'no 10.9 type for this folder'}</span>`
    : `<b>Popper</b> <span class="muted small">${esc(b.popper_folder)}</span>`;
  const open = ME_OPEN[b.key + ':' + side];
  const rows = files.map(f => `<div class="me-file ${sel && sel.path === f.path ? 'sel' : ''}" data-p="${esc(f.path)}" data-b="${esc(b.key)}" data-s="${side}" ${f.kind === 'image' || f.kind === 'video' ? `data-hv="${esc(f.path)}" data-hvn="${esc(f.name)}"` : ''} title="${open === f.path ? 'Hide it' : 'Show it, and pick it to copy'}"><span class="nm">${esc(f.name)}</span><span class="muted small">${meSize(f.size)}</span>${meDup(b, f)}<span class="me-eye small">${open === f.path ? 'Hide' : 'Show'}</span></div>`).join('')
    || `<div class="muted small">${here && b.note ? esc(b.note) : 'none'}</div>`;
  const view = open && files.some(f => f.path === open) ? `<div class="me-view" data-p="${esc(open)}" data-b="${esc(b.key)}" data-s="${side}"></div>` : '';
  const nothere = !here && !b.target.ok ? `<div class="warn small">${esc(b.target.reason)}</div>` : '';
  const other = here ? (b.target.ok ? 'Popper' : '') : (b.vpx ? '10.9' : '');
  const drop = can ? `<div class="me-dropz" data-b="${esc(b.key)}" data-s="${side}">Drag a file here to add it as ${here ? '(' + esc(type) + ')' : esc(b.popper_folder)}
      <div><button class="small me-browse" data-b="${esc(b.key)}" data-s="${side}">Browse...</button>${other ? ` <label class="ck small"><input type="checkbox" class="me-both" data-b="${esc(b.key)}" data-s="${side}" ${(here ? b.popper_files : b.vpx_files).length ? '' : 'checked'}> also in ${other}</label>` : ''}</div>
      <div class="me-newfile small"></div></div>` : '';
  return `<div class="me-panel" data-side="${side}"><div class="me-ph">${head} <button class="small me-folder" data-b="${esc(b.key)}" data-s="${side}">Open folder</button></div>${rows}${view}${nothere}${drop}</div>`;
}
function meDir(b, dest) {  // one direction of the copy between the boxes: a big arrow, the type it is saved as, and Add or Replace when the name is taken
  const from = dest === 'vpx' ? 'popper' : 'vpx', f = meSel(b, from), a = meAsOptions(b, dest);
  if (!f || (dest === 'popper' && !b.target.ok) || (dest === 'vpx' && !b.vpx)) return '';  // nothing to copy, or no place for it on that side
  const arrow = dest === 'popper' ? '\u2192' : '\u2190', to = dest === 'popper' ? 'Popper' : '10.9';
  return `<div class="me-foot" data-b="${esc(b.key)}" data-s="${dest}">
    <button class="primary me-do me-arrow" data-b="${esc(b.key)}" data-s="${dest}" title="Copy the ${from === 'vpx' ? '10.9' : 'Popper'} file picked to ${to}" disabled>${arrow}</button>
    <select class="me-as" data-b="${esc(b.key)}" data-s="${dest}" title="Saved in ${to} as">${a.cur ? '' : '<option value="">Choose a type</option>'}${a.opts.map(o => `<option value="${esc(o.key)}" ${o.key === a.cur ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}</select>
    <select class="me-how" data-b="${esc(b.key)}" data-s="${dest}" style="display:none"><option value="add">Add to</option><option value="replace">Replace Existing</option></select>
    <span class="me-plan small muted"></span></div>`;
}
let ME_EDIT = '', ME_SCROLL_TO = false, ED_VIEWS = null;
const ME_ROLE = {Playfield: 'Playfield', Backglass: 'Backglass', FullDMD: 'ScoreView', Topper: 'Topper', DMD: 'DMD', Other1: 'Other1', Other2: 'Other2'};
function meScreens(key) {  // from What Shows Where & When: the monitor a type is on, what draws it while playing, and whether Popper shows its default
  const out = {monitor: '', play: [], popDefault: false};
  for (const sc of (ED_VIEWS && ED_VIEWS.screens) || []) {
    for (const it of sc.play || []) if (it.label !== 'Popper, kept on' && ME_ROLE[it.role] === key) { out.play.push(it); out.monitor = sc.id; }
    for (const it of sc.popper || []) if ((it.label === 'Wheel' ? 'Wheel' : ME_ROLE[it.role]) === key) { if (it.tag === 'default') out.popDefault = true; if (!out.monitor) out.monitor = sc.id; }
    if (!out.monitor && sc.roles.some(r => ME_ROLE[r] === key)) out.monitor = sc.id;
  }
  return out;
}
function meCellHtml(files, b2s, def) {
  const own = files.filter(f => f.from !== 'b2s'), pic = files.find(f => f.kind === 'image' || f.kind === 'video');
  if (!own.length && !b2s) return def ? '<span class="warn">&lt;popper default&gt;</span>' : '<span class="err">&lt;blank&gt;</span>';
  const html = (own.length ? esc(own[0].name) + (own.length > 1 ? ` <span class="muted small">+${own.length - 1} more</span>` : '') : '')
    + (b2s ? `${own.length ? ' ' : ''}<span class="tag other">B2S</span>${own.length ? '' : ' <span class="muted small">.directb2s backglass</span>'}` : '');
  return pic ? `<span data-hv="${esc(pic.path)}" data-hvn="${esc(pic.name)}">${html}</span>` : html;
}
function drawEditor() {
  if (!ME) { $('me-blocks').innerHTML = ''; return; }
  const prio = $('vw-prio').checked;
  const rows = ME.blocks.map(b => {
    const open = ME_EDIT === b.key, sc = meScreens(b.key);
    const vpx = b.vpx ? meCellHtml(b.vpx_files, b.b2s, false) : '<span class="muted small">Popper only</span>';
    const pop = meCellHtml(b.popper_files, false, sc.popDefault);
    const play = !['Playfield', 'Backglass', 'ScoreView', 'Topper'].includes(b.key) ? '<span class="muted small">-</span>'
      : sc.play.length ? sc.play.map(it => `<div>${it.tag === 'blank' ? '<span class="err">&lt;blank&gt;</span>' : esc(it.text)}${it.file ? `<div class="small muted">${esc(it.file)}</div>` : ''}${prio && it.priority ? `<div class="small muted">${esc(it.priority)}</div>` : ''}</div>`).join('')
      : '<span class="muted small">not on a monitor</span>';
    const main = `<tr class="me-row ${open ? 'open' : ''}" data-k="${esc(b.key)}"><th>${esc(b.key)}<div class="small muted">${sc.monitor ? esc(shortName(sc.monitor)) : ''}</div></th>
      <td ${b.vpx ? `class="me-cell" data-dz="ed" data-b="${esc(b.key)}" data-s="vpx" title="Drop a file here to add it as (${esc(b.vpx)})"` : ''}>${vpx}</td>
      <td ${b.target.ok ? `class="me-cell" data-dz="ed" data-b="${esc(b.key)}" data-s="popper" title="Drop a file here to add it to Popper ${esc(b.popper_folder)}"` : ''}>${pop}</td><td>${play}</td><td><button class="me-edit ${open ? 'primary' : 'pencil'}" data-k="${esc(b.key)}" title="${open ? 'Close' : 'Edit'}" aria-label="${open ? 'Close' : 'Edit'}">${open ? 'Close' : '\u270E'}</button></td></tr>`;
    return main + (open ? `<tr class="me-edit-row"><td colspan="5"><div class="me-block" data-k="${esc(b.key)}"><div class="me-three">${mePanel(b, 'vpx')}<div class="me-dirs">${meDir(b, 'popper')}${meDir(b, 'vpx')}</div>${mePanel(b, 'popper')}</div></div></td></tr>` : '');
  }).join('');
  $('me-blocks').innerHTML = `<div class="small muted" style="margin:6px 0">${ME.known ? `Popper calls this table <b>${esc(ME.game)}</b>.` : '<span class="warn">Popper has no entry for this table\'s .vpx, so nothing can be saved in Popper for it.</span>'}</div>
    <table id="me-grid" class="at-views" style="width:100%"><thead><tr><th>Type</th><th>VPX 10.9 <span class="small muted">medias</span></th><th>Popper <span class="small muted">POPMedia</span></th><th>Playing</th><th></th></tr></thead><tbody>${rows}</tbody></table>`;
  const root = $('me-blocks');
  root.querySelectorAll('.me-edit').forEach(b => b.onclick = () => { ME_EDIT = ME_EDIT === b.dataset.k ? '' : b.dataset.k; drawEditor(); });
  root.querySelectorAll('.me-file').forEach(d => d.onclick = () => {  // pick it (for a copy), and show it, or hide it when it is shown
    const k = d.dataset.b + ':' + d.dataset.s; ME_SEL[k] = d.dataset.p; ME_OPEN[k] = ME_OPEN[k] === d.dataset.p ? '' : d.dataset.p; drawEditor(); });
  root.querySelectorAll('.me-as').forEach(sel => sel.onchange = () => { ME_AS[sel.dataset.b + ':' + sel.dataset.s] = sel.value; mePlan([[sel.dataset.b, sel.dataset.s]]); });
  root.querySelectorAll('.me-how').forEach(c => c.onchange = () => { ME_HOW[c.dataset.b + ':' + c.dataset.s] = c.value; mePlan([[c.dataset.b, c.dataset.s]]); });
  root.querySelectorAll('.me-do').forEach(btn => btn.onclick = () => meCopy(btn.dataset.b, btn.dataset.s));
  root.querySelectorAll('.me-folder').forEach(btn => btn.onclick = () => guard(async () => { const r = await api('/api/media-open', {table: SWT, side: btn.dataset.s, key: btn.dataset.b}); banner(r.message, 'ok'); }));
  root.querySelectorAll('.me-dropz').forEach(z => {
    z.ondragover = e => { e.preventDefault(); z.classList.add('over'); };
    z.ondragleave = () => z.classList.remove('over');
    z.ondrop = e => { e.preventDefault(); z.classList.remove('over'); const f = DROP.files && e.dataTransfer.files && e.dataTransfer.files[0]; if (f) meAdd(z.dataset.b, z.dataset.s, {file: f, name: f.name}); };
  });
  root.querySelectorAll('.me-browse').forEach(btn => btn.onclick = () => guard(async () => {
    const r = await api('/api/media-browse', {table: SWT}); if (r.path) meAdd(btn.dataset.b, btn.dataset.s, {path: r.path, name: r.path.split(/[\\/]/).pop()}); }));
  root.querySelectorAll('.me-view').forEach(v => meShow(v));
  hvWire(root);
  if (ME_EDIT) mePlan([[ME_EDIT, 'vpx'], [ME_EDIT, 'popper']]);
  const opened = root.querySelector('.me-edit-row');
  if (opened && ME_SCROLL_TO) { opened.previousElementSibling.scrollIntoView({block: 'start', behavior: 'smooth'}); ME_SCROLL_TO = false; }
}
function meAdd(k, side, x) {  // a dropped or browsed file: shown, then Save (in this box, and the other side too when ticked)
  const box = $('me-blocks').querySelector(`.me-dropz[data-b="${CSS.escape(k)}"][data-s="${side}"] .me-newfile`);
  if (!box) return;
  const ext = (/\.[^.]+$/.exec(x.name) || [''])[0].toLowerCase(), url = x.file ? URL.createObjectURL(x.file) : meUrl(x.path);
  const pic = ME_PLAYS.image.includes(ext), vid = ME_PLAYS.video.includes(ext), snd = ME_PLAYS.audio.includes(ext);
  box.innerHTML = `<div><b>${esc(x.name)}</b>${x.file ? ` ${meSize(x.file.size)}` : ''}</div><div class="bl-prev">${pic ? `<img alt="" src="${url}">` : vid ? `<video muted loop autoplay playsinline controls src="${url}"></video>` : snd ? `<audio controls src="${url}"></audio>` : ''}</div>
    <label class="ck small" title="Otherwise it is added beside a file already there, as (2)"><input type="checkbox" class="me-addrepl"> Replace the file there instead (it is kept)</label> <button class="primary small me-addsave">Save</button>`;
  box.querySelector('.me-addsave').onclick = () => guard(async () => {
    const b = ME.blocks.find(y => y.key === k), both = box.parentNode.querySelector('.me-both'), replace = box.querySelector('.me-addrepl').checked;
    const targets = [{side, key: side === 'vpx' ? b.vpx : b.key}];
    if (both && both.checked) targets.push(side === 'vpx' ? {side: 'popper', key: b.key} : {side: 'vpx', key: b.vpx});
    let r;
    if (x.file) {
      const q = `table=${encodeURIComponent(SWT)}&name=${encodeURIComponent(x.name)}&targets=${encodeURIComponent(JSON.stringify(targets))}&replace=${replace ? 1 : 0}&add=${replace ? 0 : 1}`;
      const res = await fetch('/api/media-upload?' + q, {method: 'POST', headers: {'X-Token': TOKEN, 'Content-Type': 'application/octet-stream'}, body: x.file});
      r = await res.json(); if (!res.ok) throw new Error(r.error || res.statusText);
    } else r = await api('/api/media-place', {table: SWT, path: x.path, targets, replace, add: !replace});
    banner(r.message, 'ok'); await meChanged();
  });
}
async function meChanged() {  // after a copy or a new file: the grid, Undo, and the table's rows elsewhere
  await loadViews(); drawEditorHead(); mgOne(SWT); atOne(SWT);
}
function meShow(v) {  // the file shown big: a picture, a video or a sound the browser plays; a still frame of one it cannot
  const b = ME.blocks.find(x => x.key === v.dataset.b), f = (v.dataset.s === 'vpx' ? b.vpx_files : b.popper_files).find(x => x.path === v.dataset.p);
  if (!f) return;
  const ext = meExt(f), plays = (ME_PLAYS[f.kind] || []).includes(ext);
  const still = async why => {
    v.innerHTML = '<span class="muted small">Making a picture ...</span>';
    try { const r = await api('/api/media-poster', {path: f.path}); v.innerHTML = `<img alt="" src="${meUrl(r.path)}"><div class="muted small">A still frame: ${esc(why)}</div>`; }
    catch (e) { v.innerHTML = `<div class="warn small">${esc(why)} ${esc(e.message)}</div>`; }
  };
  if (f.kind === 'image' && plays) v.innerHTML = `<img alt="${esc(f.name)}" src="${meUrl(f.path)}">`;
  else if (f.kind === 'audio' && plays) v.innerHTML = `<audio controls src="${meUrl(f.path)}"></audio>`;
  else if (f.kind === 'video' && plays) {
    v.innerHTML = `<video controls muted loop autoplay playsinline src="${meUrl(f.path)}"></video>`;
    v.querySelector('video').onerror = () => still('this browser cannot play the video.');
  } else if (f.kind === 'audio') v.innerHTML = '<div class="warn small">This browser cannot play this sound file.</div>';
  else still(`this browser cannot show a ${ext || 'file'} file.`);
}
const ME_HOW = {};  // per box and direction: 'add' (beside the file there, the default) or 'replace'
async function mePlan(pairs) {  // what each arrow would do: the name the file gets, and Add or Replace when it is taken
  const items = [];
  for (const [k, s] of pairs) {
    const b = ME.blocks.find(x => x.key === k), other = s === 'vpx' ? 'popper' : 'vpx', f = b && meSel(b, other), as = b ? meAsOptions(b, s).cur : '';
    const foot = $('me-blocks').querySelector(`.me-foot[data-b="${CSS.escape(k)}"][data-s="${s}"]`);
    if (!foot || !f || !as) continue;
    items.push({id: k + ':' + s, file: f.path, to_side: s, to_key: as});
  }
  if (!items.length) return;
  const table = SWT, r = await api('/api/media-plan', {table, items});
  if (table !== SWT) return;
  for (const it of items) {
    const [k, s] = [it.id.slice(0, it.id.lastIndexOf(':')), it.id.slice(it.id.lastIndexOf(':') + 1)], p = r.plans[it.id];
    const foot = $('me-blocks').querySelector(`.me-foot[data-b="${CSS.escape(k)}"][data-s="${s}"]`);
    if (!foot || !p) continue;
    const how = ME_HOW[it.id] || 'add', sel = foot.querySelector('.me-how'), note = foot.querySelector('.me-plan');
    sel.style.display = p.ok && p.exists ? '' : 'none'; sel.value = how;
    foot.querySelector('.me-do').disabled = !p.ok;
    note.className = 'me-plan small ' + (p.ok ? 'muted' : 'warn');
    note.textContent = !p.ok ? p.error : !p.exists ? `Saved as ${p.dest}` : how === 'replace' ? `Replaces ${p.dest} (the old one is kept; Undo puts it back)` : `Added as ${p.extra}, next to ${p.dest}`;
  }
}
async function meCopy(k, s) {
  if (ME_BUSY) return;
  const b = ME.blocks.find(x => x.key === k), other = s === 'vpx' ? 'popper' : 'vpx', f = meSel(b, other), as = meAsOptions(b, s).cur;
  ME_BUSY = true;
  try {
    const how = ME_HOW[k + ':' + s] || 'add';
    const r = await api('/api/media-copy2', {table: SWT, file: f.path, to_side: s, to_key: as, add: how === 'add', replace: how === 'replace'});
    banner(r.message, 'ok'); await meChanged();
  } catch (e) { banner(e.message, 'err'); } finally { ME_BUSY = false; }
}
async function loadMediaEditor() { await loadViews(); }
let ED_FROM = '', ED_SCROLL = 0;
async function openMediaEditor(t, from, key) {  // the Editor's media, at one type (from Inspect or the Media tab: the back button brings it back as it was)
  ED_SCROLL = window.scrollY; ED_FROM = from || ''; ME_EDIT = key || ''; ME_SCROLL_TO = !!key;
  showTab('table'); await pickTable(t); drawEditorHead();
}
$('ed-back').onclick = () => { const to = ['media', 'overview', 'inspect', 'files'].includes(ED_FROM) ? ED_FROM : 'all'; ED_FROM = ''; showTab(to); setTimeout(() => window.scrollTo(0, ED_SCROLL), 50); };
// ---------- Overview: Inspect, the screens and the files of every table on one page
let OV_VIEW = 'inspect', OV_OPEN = '';
const OV_SEL = new Set(), OV_STATUS = new Set(), OV_KIND = new Set();
let OV_TYPE = new Set((store.getItem('fitter-ov-type') || '').split(',').filter(Boolean));  // the file columns switched off
const ovRows = () => {
  const q = $('ov-search').value.trim().toLowerCase();
  return atLiveRows().filter(x => (!OV_STATUS.size || OV_STATUS.has(x.status)) && (OV_VIEW !== 'inspect' || !OV_KIND.size || x.kinds.some(k => OV_KIND.has(k))) && (!q || x.r.table.toLowerCase().includes(q)));
};
const ovDot = st => `<span class="dot ${st}" title="${AT_LABEL[st]}"></span>`;
const ovTick = t => `<input type="checkbox" class="ov-sel" data-t="${esc(t)}" ${OV_SEL.has(t) ? 'checked' : ''}>`;
function ovSelNote() {
  const n = (AT ? AT.rows : []).filter(r => OV_SEL.has(r.table)).length;
  $('ov-fixsel').disabled = !n; $('ov-selnote').textContent = n ? `${n} table(s) selected` : '';
}
function ovWire(root) {
  root.querySelectorAll('.ov-sel').forEach(c => c.onchange = () => { c.checked ? OV_SEL.add(c.dataset.t) : OV_SEL.delete(c.dataset.t); ovSelNote(); });
  root.querySelectorAll('.ov-edit').forEach(b => b.onclick = () => guard(() => openMediaEditor(b.dataset.t, 'overview')));
}
function ovDraw() {
  if (CUR_TAB !== 'overview') return;
  $('ov-views').querySelectorAll('button').forEach(b => b.className = 'pill' + (b.dataset.v === OV_VIEW ? ' on' : ''));
  $('ov-front').querySelectorAll('button').forEach(b => b.className = 'pill' + (b.dataset.f === G.front ? ' on' : ''));
  ['inspect', 'screens', 'files'].forEach(v => $('ov-' + v).style.display = v === OV_VIEW ? '' : 'none');
  $('ov-big-l').style.display = OV_VIEW === 'files' ? '' : 'none';
  if (!AT) return;
  const live = atLiveRows();
  const pill = (set, k, label, n) => `<button class="pill ${set.has(k) ? 'on' : ''}" data-k="${esc(k)}">${esc(label)}${n === null ? '' : ` (${n})`}</button>`;
  $('ov-status').innerHTML = '<span class="small muted">Show:</span> ' + ['problem', 'review', 'healthy'].map(st => pill(OV_STATUS, st, AT_LABEL[st], live.filter(x => x.status === st).length)).join('') + (OV_STATUS.size ? '' : ' <span class="small muted">every table</span>');
  $('ov-status').querySelectorAll('button').forEach(b => b.onclick = () => { OV_STATUS.has(b.dataset.k) ? OV_STATUS.delete(b.dataset.k) : OV_STATUS.add(b.dataset.k); ovDraw(); });
  const cols = MG ? MG.columns.filter(c => MG.rows.some(r => r.cells.some(x => x.key === c.key))) : [];
  if (OV_VIEW === 'inspect') $('ov-kinds').innerHTML = '<span class="small muted">Kind:</span> ' + Object.entries(AT_KINDS()).map(([k, l]) => pill(OV_KIND, k, l, live.filter(x => x.kinds.includes(k)).length)).join('');
  else if (OV_VIEW === 'files') $('ov-kinds').innerHTML = '<span class="small muted">Type:</span> ' + cols.map(c => `<button class="pill ${OV_TYPE.has(c.key) ? '' : 'on'}" data-k="${esc(c.key)}">${esc(c.key)}</button>`).join('');
  else $('ov-kinds').innerHTML = '';
  $('ov-kinds').querySelectorAll('button').forEach(b => b.onclick = () => {
    const set = OV_VIEW === 'files' ? OV_TYPE : OV_KIND; set.has(b.dataset.k) ? set.delete(b.dataset.k) : set.add(b.dataset.k);
    if (OV_VIEW === 'files') store.setItem('fitter-ov-type', [...OV_TYPE].join(',') || ' '); ovDraw(); });
  $('ov-when').textContent = AT.running ? '' : AT.when ? `Checked ${AT.when}` : '';
  const rows = ovRows();
  if (OV_VIEW === 'inspect') ovInspect(rows); else if (OV_VIEW === 'screens') ovScreens(rows); else ovFiles(rows, cols);
  ovSelNote();
}
function ovInspect(rows) {
  const menu = G.front === 'popper' ? 'Popper menu' : 'VPX menu';
  const chip = (n, what, cls) => n ? `<span class="tag ${cls}">${n} ${what}</span>` : '';
  const prob = (r, k) => r.items.filter(i => i.kind === k && i.level === 'problem').length;
  $('ov-head').innerHTML = `<tr><th style="width:24px"></th><th style="width:24px"></th><th style="width:24px"></th><th>Table</th><th>Screens / Layout</th><th>MediaLoop settings</th><th>${menu}</th><th>Playing</th><th></th></tr>`;
  $('ov-rows').innerHTML = rows.map(x => {
    const r = x.r, open = OV_OPEN === r.table, sp = prob(r, 'screens'), mp = prob(r, 'medialoop');
    const detail = !open ? '' : `<tr class="at-detail"><td></td><td colspan="8">${r.items.map((i, k) => `<div class="at-item"><span class="tag c-problem">Problem</span><span class="tag kind-${i.kind}">${esc(AT.kinds[i.kind] || i.kind)}</span>${i.kind === 'screens' ? `<button class="small ov-show" data-k="${k}">Show</button>` : ''}<span class="at-text">${esc(i.text)}</span></div>`).join('')}
      <div class="small muted" style="margin:8px 0 2px">What shows where and when</div><div style="overflow-x:auto"><table class="at-views" id="ov-views-t"><tr><td class="muted small">Loading ...</td></tr></table></div><div id="ov-lines"></div></td></tr>`;
    return `<tr class="at-row"><td><button class="small ov-open" data-t="${esc(r.table)}">${open ? '\u25BE' : '\u25B8'}</button></td><td>${ovTick(r.table)}</td><td>${ovDot(x.status)}</td><td>${esc(r.table)}</td>
      <td>${chip(sp, sp > 1 ? 'problems' : 'problem', 'c-problem')}</td><td>${chip(mp, mp > 1 ? 'problems' : 'problem', 'c-problem')}</td><td>${chip(x.menu, 'missing', 'c-missing')}</td><td>${chip(x.play, 'missing', 'c-missing')}</td><td>${pencilBtn('ov-edit', r.table)}</td></tr>${detail}`;
  }).join('') || '<tr><td colspan="9" class="muted">No table matches the filters.</td></tr>';
  ovWire($('ov-rows'));
  $('ov-rows').querySelectorAll('.ov-open').forEach(b => b.onclick = () => { OV_OPEN = OV_OPEN === b.dataset.t ? '' : b.dataset.t; ovDraw(); });
  const opened = rows.find(x => x.r.table === OV_OPEN);
  if (!opened) return;
  $('ov-rows').querySelectorAll('.ov-show').forEach(b => b.onclick = () => showProblem(opened.r.items[Number(b.dataset.k)]));
  guard(async () => {
    const t = OV_OPEN, r = VIEWS[t] || (VIEWS[t] = await api('/api/views', {table: t}));
    if (OV_OPEN !== t || !$('ov-views-t')) return;
    const v = inspectViews(t, r, false); $('ov-views-t').innerHTML = v.table; $('ov-lines').innerHTML = v.lines;
  });
}
function ovScreens(rows) {
  const names = new Set(rows.map(x => x.r.table));
  const list = ((G.data && G.data.rows) || []).filter(gr => names.has(gr.table));
  blTable(list, $('ov-bl-head'), $('ov-bl-rows'), 'overview', t => { OV_VIEW = 'inspect'; OV_OPEN = t; ovDraw(); });
  $('ov-bl-rows').querySelectorAll('.bl-name').forEach(td => {
    const a = td.querySelector('a'), x = rows.find(y => y.r.table === a.dataset.t);
    td.insertAdjacentHTML('afterbegin', `${ovTick(a.dataset.t)} ${x ? ovDot(x.status) : ''} `);
  });
  ovWire($('ov-bl-rows'));
}
const ovThumb = (path, b2s) => '/thumb?t=' + encodeURIComponent(TOKEN) + (b2s ? '&b2s=' + encodeURIComponent(b2s) : '&p=' + encodeURIComponent(path));
function ovSlot(r, c, side) {  // one side of a cell: a picture of its file, a tick for a file with no picture, or a cross
  const label = side === 'vpx' ? '10.9' : 'Popper';
  const names = side === 'vpx' ? c.vpx_files : c.popper_files, path = side === 'vpx' ? c.vpx_path : c.popper_path;
  if (side === 'vpx' && !c.vpx) return `<div class="ov-s"><span class="muted">\u2013</span><small>${label}</small></div>`;
  const b2s = side === 'vpx' && !path && c.b2s;
  if (!path && !b2s) return `<div class="ov-s"><span class="ov-n">\u2717</span><small>${label}</small></div>`;
  const sound = /\.(mp3|ogg|wav|wma|flac|m4a)$/i.test(path || '');
  const pic = sound ? '<span class="ov-y">\u266A</span>' : `<img loading="lazy" alt="" src="${ovThumb(path, b2s ? r.table : '')}">`;
  return `<div class="ov-s" data-name="${esc(b2s ? "the table's .directb2s backglass" : names.join(', '))}" data-side="${label}">${pic}<small><span class="ov-y">\u2713</span> ${label}${names.length > 1 ? ' +' + (names.length - 1) : ''}</small></div>`;
}
function ovFiles(rows, cols) {
  if (!MG) { $('ov-ft-head').innerHTML = ''; $('ov-ft-rows').innerHTML = '<tr><td class="muted">Checking ...</td></tr>'; return; }
  const show = cols.filter(c => !OV_TYPE.has(c.key)), by = Object.fromEntries(MG.rows.map(r => [r.table, r]));
  const wrap = $('ov-ft').parentNode, at = [wrap.scrollLeft, wrap.scrollTop];
  $('ov-ft').className = $('ov-big').checked ? 'big' : '';
  $('ov-ft-head').innerHTML = `<tr><th class="ov-first">Table</th>${show.map(c => `<th>${esc(c.key)}</th>`).join('')}</tr>`;
  $('ov-ft-rows').innerHTML = rows.map(x => {
    const r = by[x.r.table];
    return `<tr><td class="ov-first">${ovTick(x.r.table)} ${ovDot(x.status)} ${esc(x.r.table)} ${pencilBtn('ov-edit', x.r.table)}</td>`
      + show.map(c => { const cell = r && r.cells.find(y => y.key === c.key); return cell ? `<td class="ov-c" data-t="${esc(x.r.table)}" data-k="${esc(c.key)}"><div class="ov-pair">${ovSlot(r, cell, 'vpx')}${ovSlot(r, cell, 'popper')}</div></td>` : '<td></td>'; }).join('') + '</tr>';
  }).join('') || `<tr><td class="muted" colspan="${show.length + 1}">No table matches the filters.</td></tr>`;
  wrap.scrollLeft = at[0]; wrap.scrollTop = at[1];
  ovWire($('ov-ft-rows'));
  $('ov-ft-rows').querySelectorAll('img').forEach(i => i.onerror = () => { i.replaceWith(Object.assign(document.createElement('span'), {className: 'muted', textContent: '\u25B6'})); });  // no picture of it
  $('ov-ft-rows').querySelectorAll('td.ov-c').forEach(td => td.onclick = () => { $('ov-zoom').style.display = 'none'; guard(() => openMediaEditor(td.dataset.t, 'overview', td.dataset.k)); });
  $('ov-ft-rows').querySelectorAll('.ov-s[data-name]').forEach(d => {
    d.onmouseenter = () => { const img = d.querySelector('img'); $('ov-zoom').innerHTML = (img ? `<img alt="" src="${img.src}">` : '') + `<b>${d.dataset.side}</b> ${esc(d.dataset.name)}`; $('ov-zoom').style.display = 'block'; };
    d.onmouseleave = () => { $('ov-zoom').style.display = 'none'; };
  });
}
$('ov-views').querySelectorAll('button').forEach(b => b.onclick = () => { OV_VIEW = b.dataset.v; ovDraw(); });
$('ov-front').querySelectorAll('button').forEach(b => b.onclick = () => { G.front = b.dataset.f; store.setItem('fitter-guide-front', G.front); ovDraw(); });
$('ov-search').oninput = () => ovDraw();
$('ov-big').checked = store.getItem('fitter-ov-big') === '1';
$('ov-big').onchange = () => { store.setItem('fitter-ov-big', $('ov-big').checked ? '1' : ''); ovDraw(); };
$('ov-again').onclick = () => guard(async () => { await loadAll(true); await loadMediaGrid(true); });
$('ov-selall').onclick = () => { ovRows().forEach(x => OV_SEL.add(x.r.table)); ovDraw(); };
$('ov-selnone').onclick = () => { OV_SEL.clear(); ovDraw(); };
$('ov-fixsel').onclick = () => fixSelected(OV_SEL);
function fixSelected(sel) {  // every fix and copy for the tables ticked, listed for approval
  FX = fxItems(sel);
  const mine = G.front === 'popper' ? 'popper' : 'vpx', other = mine === 'popper' ? 'vpx' : 'popper', name = s => s === 'popper' ? 'Popper' : 'VPX';
  const have = new Set(FX.filter(x => x.kind === 'gap' && x.fix.action === 'copy').map(x => `${x.table}|${x.fix.to}|${x.fix.type}`));
  const optional = [];
  for (const r of (MG ? MG.rows : []).filter(r => sel.has(r.table))) {
    for (const c of r.cells.filter(c => c.vpx)) {
      const vpx = c.vpx_files.length > 0 || c.b2s, pop = c.popper_files.length > 0;
      for (const to of [mine, other]) {
        const wanted = to === 'popper' ? r.known && !pop && vpx : !vpx && pop;
        if (!wanted || have.has(`${r.table}|${to}|${c.key}`)) continue;
        (to === mine ? FX : optional).push({kind: 'bulk', table: r.table, type: c.key, to, off: to !== mine, text: `${c.key}: copy from ${name(to === mine ? other : mine)} to ${name(to)}`});
      }
    }
  }
  FX.push(...optional);
  fxShow((AT ? AT.rows : []).filter(r => sel.has(r.table)).length, 'Nothing the app can fix or copy for the tables selected. A file no side has is added in the Editor.');
}
// ---------- Inspect and Files: the two new pages made from the Overview (Overview, Inspect and Media Map above stay, marked old)
const PAGE_SIZES = [25, 50, 100, 250, 0];  // 0: all
const pageSizeOf = key => { const v = store.getItem(key); return v !== null && PAGE_SIZES.includes(Number(v)) ? Number(v) : 50; };
function pageOf(list, st) {  // the slice of list on the page st.page at st.size per page
  const pages = st.size ? Math.max(1, Math.ceil(list.length / st.size)) : 1;
  st.page = Math.min(Math.max(st.page, 0), pages - 1);
  return {pages, rows: st.size ? list.slice(st.page * st.size, (st.page + 1) * st.size) : list, total: list.length,
    from: list.length ? (st.size ? st.page * st.size + 1 : 1) : 0, to: st.size ? Math.min(list.length, (st.page + 1) * st.size) : list.length};
}
function pagerDraw(id, st, pg) {
  $(id + '-range').textContent = pg.total ? `${pg.from}\u2013${pg.to} of ${pg.total}` : 'no tables';
  $(id + '-prev').style.display = $(id + '-next').style.display = pg.pages > 1 ? '' : 'none';
  $(id + '-prev').disabled = st.page <= 0; $(id + '-next').disabled = st.page >= pg.pages - 1;
}
function pagerWire(id, key, st, draw) {
  $(id + '-size').innerHTML = PAGE_SIZES.map(n => `<option value="${n}">${n || 'All'}</option>`).join('');
  $(id + '-size').value = String(st.size);
  $(id + '-size').onchange = () => { st.size = Number($(id + '-size').value); st.page = 0; store.setItem(key, st.size); draw(); };
  $(id + '-prev').onclick = () => { st.page--; draw(); };
  $(id + '-next').onclick = () => { st.page++; draw(); };
}
// a picture of a file shown larger where you point (Files and Inspect's Full view)
function pvShow(path, text, b2s) {
  $('pv-zoom').innerHTML = `<img alt="" src="${ovThumb(path, b2s || '')}"><div>${esc(text)}</div>`; $('pv-zoom').style.display = 'block';
  const im = $('pv-zoom').querySelector('img'); if (im) im.onerror = () => im.remove();
}
const MAG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6.5"/><path d="M15 15l6 6"/></svg>';
const pvHide = () => { $('pv-zoom').style.display = 'none'; };
const pencilBtn = (cls, t) => `<button class="small pencil ${cls}" data-t="${esc(t)}" title="Edit" aria-label="Edit">\u270E</button>`;
const hvWire = root => root.querySelectorAll('[data-hv]').forEach(x => { x.onmouseenter = () => pvShow(x.dataset.hv, x.dataset.hvn || x.textContent.trim()); x.onmouseleave = pvHide; });  // a picture where you point

// ---------- Inspect: every table, in a Compact or a Full view
const IN = {view: store.getItem('fitter-in-view') === 'full' ? 'full' : 'compact', open: '', focus: '', page: 0, size: pageSizeOf('fitter-in-size')};
const IN_SEL = new Set(), IN_STATUS = new Set(), IN_KIND = new Set();
const inRows = () => {
  const q = $('in-search').value.trim().toLowerCase();
  return atLiveRows().filter(x => (!IN_STATUS.size || IN_STATUS.has(x.status)) && (IN.view !== 'compact' || !IN_KIND.size || x.kinds.some(k => IN_KIND.has(k))) && (!q || x.r.table.toLowerCase().includes(q)));
};
const inTick = t => `<input type="checkbox" class="in-sel" data-t="${esc(t)}" ${IN_SEL.has(t) ? 'checked' : ''}>`;
function inSelNote() {
  const n = (AT ? AT.rows : []).filter(r => IN_SEL.has(r.table)).length;
  $('in-fixsel').disabled = !n; $('in-selnote').textContent = n ? `${n} table(s) selected` : '';
}
function inWire(root) {
  root.querySelectorAll('.in-sel').forEach(c => c.onchange = () => { c.checked ? IN_SEL.add(c.dataset.t) : IN_SEL.delete(c.dataset.t); inSelNote(); });
  root.querySelectorAll('.in-edit').forEach(b => b.onclick = () => guard(() => openMediaEditor(b.dataset.t, 'inspect')));
}
function recDraw(box, btn, key, def) {
  const open = (store.getItem(key) ?? def) === '1';
  $(box).style.display = open ? '' : 'none'; $(box).innerHTML = open ? recText() : '';
  $(btn).className = 'small' + (open ? ' on' : '');
}
function inDraw() {
  if (CUR_TAB !== 'inspect') return;
  recDraw('in-rec', 'in-rec-btn', 'fitter-in-rec', '1');
  $('in-views').querySelectorAll('button[data-v]').forEach(b => b.className = 'bigbtn v' + (b.dataset.v === IN.view ? ' on' : ''));
  $('in-views').querySelectorAll('button[data-f]').forEach(b => b.className = 'bigbtn f' + (b.dataset.f === G.front ? ' on' : ''));
  $('in-other-l').textContent = `Show ${G.front === 'popper' ? "VPX 10.9's" : "Popper's"} menu too`;
  $('in-compact').style.display = IN.view === 'compact' ? '' : 'none'; $('in-full').style.display = IN.view === 'full' ? '' : 'none';
  if (!AT) return;
  const live = atLiveRows();
  const pill = (set, k, label, n) => `<button class="pill ${set.has(k) ? 'on' : ''}" data-k="${esc(k)}">${esc(label)} (${n})</button>`;
  $('in-status').innerHTML = '<span class="small muted">Show:</span> ' + ['problem', 'review', 'healthy'].map(st => pill(IN_STATUS, st, AT_LABEL[st], live.filter(x => x.status === st).length)).join('') + (IN_STATUS.size ? '' : ' <span class="small muted">every table</span>');
  $('in-status').querySelectorAll('button').forEach(b => b.onclick = () => { IN_STATUS.has(b.dataset.k) ? IN_STATUS.delete(b.dataset.k) : IN_STATUS.add(b.dataset.k); IN.page = 0; inDraw(); });
  $('in-kinds').innerHTML = IN.view === 'compact' ? '<span class="small muted">Kind:</span> ' + Object.entries(AT_KINDS()).map(([k, l]) => pill(IN_KIND, k, l, live.filter(x => x.kinds.includes(k)).length)).join('') : '';
  $('in-kinds').querySelectorAll('button').forEach(b => b.onclick = () => { IN_KIND.has(b.dataset.k) ? IN_KIND.delete(b.dataset.k) : IN_KIND.add(b.dataset.k); IN.page = 0; inDraw(); });
  $('in-when').textContent = AT.running ? '' : AT.when ? `Checked ${AT.when}` : '';
  const all = inRows(), pg = pageOf(all, IN);
  pagerDraw('in', IN, pg);
  if (IN.view === 'compact') inCompact(pg.rows); else inFull(pg.rows);
  inSelNote();
}
function inCompact(rows) {
  const menu = G.front === 'popper' ? 'Popper menu' : 'VPX menu';
  const chip = (n, what, cls, t, w, tip) => n ? `<span class="tag ${cls} chipb" role="button" tabindex="0" data-t="${esc(t)}" data-w="${w}" title="${esc(tip + '\n(click to open it)')}">${n} ${what}</span>` : '';
  const few = a => a.slice(0, 5).join('\n') + (a.length > 5 ? `\n+ ${a.length - 5} more` : '');
  const kindTip = (r, k) => few(r.items.filter(i => i.kind === k && i.level === 'problem').map(i => i.text));
  const blankTip = (gr, key) => 'Shows nothing: ' + blankItems(gr, key).map(x => `${x.sc.roles.join(' + ') || x.it.role || 'a screen'} (${shortName(x.sc.id)})`).join(', ');
  const missTip = (gr, part) => 'Missing: ' + otherGaps(gr, part).map(g => g.label).join(', ');
  const prob = (r, k) => r.items.filter(i => i.kind === k && i.level === 'problem').length;
  $('in-head').innerHTML = `<tr><th style="width:24px"></th><th style="width:24px"><input type="checkbox" id="in-selpage" title="Select all on this page"></th><th style="width:64px"></th><th>Table</th><th>Screens / Layout</th><th>MediaLoop settings</th><th>${menu}</th><th>Playing</th></tr>`;
  $('in-rows').innerHTML = rows.map(x => {
    const r = x.r, gr = guRow(r.table), open = IN.open === r.table, sp = prob(r, 'screens'), mp = prob(r, 'medialoop');
    const detail = !open ? '' : `<tr class="at-detail"><td></td><td colspan="7">${r.items.map((i, k) => `<div class="at-item" data-kind="${i.kind}"><span class="tag c-problem">Problem</span><span class="tag kind-${i.kind}">${esc(AT.kinds[i.kind] || i.kind)}</span>${i.kind === 'screens' ? `<button class="small in-show" data-k="${k}">Show</button>` : ''}<span class="at-text">${esc(i.text)}</span></div>`).join('')}
      <div class="small muted" style="margin:8px 0 2px">What shows where and when</div><div style="overflow-x:auto"><table class="at-views" id="in-views-t"><tr><td class="muted small">Loading ...</td></tr></table></div><div id="in-lines"></div></td></tr>`;
    return `<tr class="at-row"><td><button class="small mag in-open ${open ? 'on' : ''}" data-t="${esc(r.table)}" title="${open ? 'Close the details' : 'Show the details'}" aria-label="${open ? 'Close the details' : 'Show the details'}">${MAG}</button></td><td>${inTick(r.table)}</td><td class="nw">${pencilBtn('in-edit', r.table)}${ovDot(x.status)}</td><td>${esc(r.table)}</td>
      <td>${chip(sp, sp > 1 ? 'problems' : 'problem', 'c-problem', r.table, 'screens', kindTip(r, 'screens'))}</td><td>${chip(mp, mp > 1 ? 'problems' : 'problem', 'c-problem', r.table, 'medialoop', kindTip(r, 'medialoop'))}</td>
      <td>${chip(x.menuBlank, 'blank', 'c-problem', r.table, 'menu', blankTip(gr, G.front))}${chip(x.menuMiss, 'missing', 'c-missing', r.table, 'menu', missTip(gr, 'menu'))}</td><td>${chip(x.playBlank, 'blank', 'c-problem', r.table, 'play', blankTip(gr, 'play'))}${chip(x.playMiss, 'missing', 'c-missing', r.table, 'play', missTip(gr, 'play'))}</td></tr>${detail}`;
  }).join('') || '<tr><td colspan="8" class="muted">No table matches the filters.</td></tr>';
  $('in-selpage').checked = rows.length > 0 && rows.every(x => IN_SEL.has(x.r.table));
  $('in-selpage').onchange = () => { rows.forEach(x => $('in-selpage').checked ? IN_SEL.add(x.r.table) : IN_SEL.delete(x.r.table)); inDraw(); };
  inWire($('in-rows'));
  $('in-rows').querySelectorAll('.in-open').forEach(b => b.onclick = () => { IN.open = IN.open === b.dataset.t ? '' : b.dataset.t; inDraw(); });
  $('in-rows').querySelectorAll('.chipb').forEach(c => { c.onclick = () => { IN.open = c.dataset.t; IN.focus = c.dataset.w; inDraw(); }; c.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); c.onclick(); } }; });
  const focus = () => {  // a chip was clicked: scroll to what it counts, and flash it
    if (!IN.focus) return;
    const w = IN.focus, label = w === 'play' ? 'Playing' : G.front === 'popper' ? 'Popper menu' : 'VPX menu';
    const el = w === 'screens' || w === 'medialoop' ? $('in-rows').querySelector(`.at-item[data-kind="${w}"]`)
      : [...($('in-views-t') ? $('in-views-t').querySelectorAll('tr') : [])].find(tr => tr.firstElementChild && tr.firstElementChild.textContent.trim() === label);
    if (!el) return;
    IN.focus = ''; el.scrollIntoView({block: 'center', behavior: 'smooth'}); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1800);
  };
  focus();
  const opened = rows.find(x => x.r.table === IN.open);
  if (!opened) return;
  $('in-rows').querySelectorAll('.in-show').forEach(b => b.onclick = () => showProblem(opened.r.items[Number(b.dataset.k)]));
  guard(async () => {
    const t = IN.open, r = VIEWS[t] || (VIEWS[t] = await api('/api/views', {table: t}));
    if (IN.open !== t || !$('in-views-t')) return;
    const v = inspectViews(t, r, $('in-other').checked); $('in-views-t').innerHTML = v.table; $('in-lines').innerHTML = v.lines; hvWire($('in-views-t')); focus();
  });
}
function inFull(rows) {
  const names = new Set(rows.map(x => x.r.table));
  const list = ((G.data && G.data.rows) || []).filter(gr => names.has(gr.table));
  blTable(list, $('in-bl-head'), $('in-bl-rows'), 'inspect', t => { IN.view = 'compact'; store.setItem('fitter-in-view', 'compact'); IN.open = t; inDraw(); }, {tweaks: true, other: $('in-other').checked});
  $('in-bl-rows').querySelectorAll('.bl-name').forEach(td => {
    const a = td.querySelector('a'), x = rows.find(y => y.r.table === a.dataset.t);
    td.insertAdjacentHTML('afterbegin', `${inTick(a.dataset.t)} ${pencilBtn('in-edit', a.dataset.t)}${x ? ovDot(x.status) : ''} `);
  });
  inWire($('in-bl-rows'));
}
$('in-views').querySelectorAll('button[data-v]').forEach(b => b.onclick = () => { IN.view = b.dataset.v; IN.page = 0; store.setItem('fitter-in-view', IN.view); inDraw(); });
$('in-views').querySelectorAll('button[data-f]').forEach(b => b.onclick = () => { G.front = b.dataset.f; store.setItem('fitter-guide-front', G.front); IN.page = 0; inDraw(); });
$('in-other').checked = store.getItem('fitter-in-other') === '1';
$('in-other').onchange = () => { store.setItem('fitter-in-other', $('in-other').checked ? '1' : ''); inDraw(); };
$('in-search').oninput = () => { IN.page = 0; inDraw(); };
$('in-rec-btn').onclick = () => { store.setItem('fitter-in-rec', (store.getItem('fitter-in-rec') ?? '1') === '1' ? '0' : '1'); inDraw(); };
$('in-again').onclick = () => guard(async () => { await loadAll(true); await loadMediaGrid(true); });
$('in-selall').onclick = () => { inRows().forEach(x => IN_SEL.add(x.r.table)); inDraw(); };
$('in-selnone').onclick = () => { IN_SEL.clear(); inDraw(); };
$('in-fixsel').onclick = () => fixSelected(IN_SEL);
pagerWire('in', 'fitter-in-size', IN, inDraw);

// ---------- Files: every table's media as pictures, with the Media Map's filters (its status, type and front end choices are shared)
const FL = {page: 0, size: pageSizeOf('fitter-fl-size')};
const FL_SEL = new Set();
const flShown = () => {
  const q = $('fl-search').value.trim().toLowerCase();
  return (MG ? MG.rows : []).filter(r => (!MG_STATUS.size || MG_STATUS.size === 3 || [...MG_STATUS].some(s => mgHas(r, s))) && (!q || r.table.toLowerCase().includes(q)));
};
function flSelNote() {
  const n = (MG ? MG.rows : []).filter(r => FL_SEL.has(r.table)).length;
  $('fl-fixsel').disabled = !n; $('fl-selnote').textContent = n ? `${n} table(s) selected` : '';
}
const flPath = (c, side) => side === 'vpx' ? (c.vpx_path || (c.b2s ? 'b2s' : '')) : c.popper_path;
function flSlot(r, c, side, as) {  // one side of a cell: a picture of its file, a tick for a file with no picture, or a cross
  const label = as || (side === 'vpx' ? 'VPX' : 'Popper');
  const names = side === 'vpx' ? c.vpx_files : c.popper_files, path = side === 'vpx' ? c.vpx_path : c.popper_path;
  if (side === 'vpx' && !c.vpx) return `<div class="ov-s"><span class="muted">\u2013</span><small>${label}</small></div>`;
  const b2s = side === 'vpx' && !path && c.b2s;
  if (!path && !b2s) return `<div class="ov-s"><span class="ov-n">\u2717</span><small>${label}</small></div>`;
  const sound = /\.(mp3|ogg|wav|wma|flac|m4a)$/i.test(path || '');
  const pic = sound ? '<span class="ov-y">\u266A</span>' : `<img loading="lazy" draggable="false" alt="" src="${ovThumb(path, b2s ? r.table : '')}">`;
  return `<div class="ov-s${as ? ' both' : ''}" data-sd="${as ? 'both' : side}" ${sound ? '' : `data-pv="1" data-b2s="${b2s ? esc(r.table) : ''}"`} ${path ? `draggable="true" data-dgt="${esc(r.table)}" data-path="${esc(path)}" data-nm="${esc(names[0] || '')}"` : ''} data-name="${esc(b2s ? "the table's .directb2s backglass" : names.join(', '))}" data-side="${label}">${pic}<small><span class="ov-y">\u2713</span> ${label}${names.length > 1 ? ' +' + (names.length - 1) : ''}</small></div>`;
}
function flCell(r, c, both, seen) {
  // a picture is drawn once: the same content on both sides of a cell is one picture, and one already drawn for
  // another type of the row (or the other side) is a note (c.vpx_id / c.popper_id are the same for the same content)
  const st = mgState(r, c), own = G.front === 'popper' ? 'popper' : 'vpx', oth = own === 'popper' ? 'vpx' : 'popper';
  const tip = [c.vpx ? `VPX 10.9: ${c.vpx_files.join(', ') || (c.b2s ? "the table's .directb2s" : '<blank>')}` : '', `Popper: ${c.popper_files.join(', ') || '<blank>'}`, 'Click to open in the Editor'].filter(Boolean).join('\n');
  const idOf = side => side === 'vpx' ? (c.vpx_id || (c.b2s && !c.vpx_path ? 'b2s:' + r.table : '')) : c.popper_id;
  const draw = (side, as) => {
    const id = idOf(side);
    if (id && seen[id]) return `<div class="ov-s note"><span class="fl-same" title="The same picture as ${esc(seen[id])}">same as ${esc(seen[id])}</span></div>`;
    if (id) seen[id] = c.key;
    return flSlot(r, c, side, as);
  };
  let inner;
  if (both) {
    const v = idOf('vpx'), p = idOf('popper');
    inner = v && v === p && !seen[v] ? `<div class="ov-pair">${(seen[v] = c.key, flSlot(r, c, 'vpx', 'VPX = Popper'))}</div>` : `<div class="ov-pair">${draw('vpx')}${draw('popper')}</div>`;
  } else if (st === 'ok') inner = draw(own);
  else if (st === 'copy') inner = `<div class="fl-copy">${draw(oth)}</div><small class="mm-copy">copy</small>`;
  else if (st === 'blank') inner = '<span class="mm-blank">&lt;blank&gt;</span>';
  else inner = '<span class="muted">-</span>';
  return `<td class="ov-c" data-dz="fl" data-t="${esc(r.table)}" data-k="${esc(c.key)}" title="${esc(tip)}">${inner}</td>`;
}
function flDraw() {
  if (CUR_TAB !== 'files') return;
  recDraw('fl-rec', 'fl-rec-btn', 'fitter-fl-rec', '0');
  $('fl-front').querySelectorAll('button[data-f]').forEach(b => b.className = 'bigbtn f' + (b.dataset.f === G.front ? ' on' : ''));
  if (!MG) { $('fl-head').innerHTML = ''; $('fl-rows').innerHTML = '<tr><td class="muted">Checking ...</td></tr>'; return; }
  const rows = MG.rows, cols = mgCols(), both = $('fl-both').checked;
  $('fl-popper').innerHTML = MG.popper ? '' : '<span class="warn">PinUP Popper was not found: set its folder under Setup.</span>';
  const pill = (set, key, label, count) => `<button class="pill ${set.has(key) ? 'on' : ''}" data-k="${esc(key)}">${esc(label)} (${count})</button>`;
  $('fl-status').innerHTML = '<span class="small muted">Show:</span> ' + ['blank', 'copy', 'ok'].map(k => pill(MG_STATUS, k, MG_LABEL[k], rows.filter(r => mgHas(r, k)).length)).join('');
  $('fl-types').innerHTML = '<span class="small muted">Type:</span> ' + cols.map(c => pill(MG_TYPE, c.key, c.key, rows.filter(r => r.cells.some(x => x.key === c.key && ['blank', 'copy'].includes(mgState(r, x)))).length)).join('')
    + ' <button class="small" id="fl-type-all">All types</button> <button class="small" id="fl-type-main" title="Playfield, Backglass, ScoreView and Wheel">Main types</button> <button class="small" id="fl-type-vpx" title="Only the types VPX 10.9 itself uses, not the ones only Popper has">VPX types</button>';
  const toggle = (set, key, store_key) => { set.has(key) ? set.delete(key) : set.add(key); store.setItem(store_key, [...set].join(',') || ' '); FL.page = 0; flDraw(); };
  $('fl-status').querySelectorAll('button').forEach(b => b.onclick = () => toggle(MG_STATUS, b.dataset.k, 'fitter-mm-status'));
  $('fl-types').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => toggle(MG_TYPE, b.dataset.k, 'fitter-mm-type'));
  const types = list => { MG_TYPE = new Set(list); store.setItem('fitter-mm-type', list.join(',')); FL.page = 0; flDraw(); };
  $('fl-type-all').onclick = () => types(cols.map(c => c.key));
  $('fl-type-main').onclick = () => types(MM_MAIN);
  $('fl-type-vpx').onclick = () => types(cols.filter(c => c.vpx).map(c => c.key));
  const all = flShown(), pg = pageOf(all, FL), show = cols.filter(c => MG_TYPE.has(c.key));
  pagerDraw('fl', FL, pg);
  $('fl-table').className = $('fl-big').checked ? 'big' : '';
  const name = {blank: 'Something is blank', copy: 'Something can be copied', ok: 'Complete', na: 'Popper does not list this table'}, dot = {blank: 'problem', copy: 'review', ok: 'healthy', na: ''};
  const wrap = $('fl-table').parentNode, at = [wrap.scrollLeft, wrap.scrollTop];
  $('fl-head').innerHTML = `<tr><th class="ov-first"><input type="checkbox" id="fl-selpage" title="Select all on this page"> Table</th>${show.map(c => `<th>${esc(c.key)}${c.vpx ? '' : '<small>Popper only</small>'}</th>`).join('')}</tr>`;
  $('fl-rows').innerHTML = pg.rows.map(r => {
    const seen = {};
    return `<tr data-t="${esc(r.table)}"><td class="ov-first"><input type="checkbox" class="fl-sel" data-t="${esc(r.table)}" ${FL_SEL.has(r.table) ? 'checked' : ''}> ${pencilBtn('fl-edit', r.table)}<span class="dot ${dot[mgRowState(r)]}" title="${name[mgRowState(r)]}"></span> ${esc(r.table)}${G.front === 'popper' && !r.known ? ' <span class="small muted" title="Popper has no entry for this table\'s .vpx">not in Popper</span>' : ''}</td>`
      + show.map(c => { const x = r.cells.find(y => y.key === c.key); return x ? flCell(r, x, both, seen) : '<td></td>'; }).join('') + '</tr>';
  }).join('') || `<tr><td colspan="${show.length + 1}" class="muted">${rows.length ? 'No table matches the filters.' : 'Not checked yet.'}</td></tr>`;
  wrap.scrollLeft = at[0]; wrap.scrollTop = at[1];
  $('fl-selpage').checked = pg.rows.length > 0 && pg.rows.every(r => FL_SEL.has(r.table));
  $('fl-selpage').onchange = () => { pg.rows.forEach(r => $('fl-selpage').checked ? FL_SEL.add(r.table) : FL_SEL.delete(r.table)); flDraw(); };
  $('fl-rows').querySelectorAll('.fl-sel').forEach(c => c.onchange = () => { c.checked ? FL_SEL.add(c.dataset.t) : FL_SEL.delete(c.dataset.t); flSelNote(); });
  $('fl-rows').querySelectorAll('.fl-edit').forEach(b => b.onclick = () => guard(() => openMediaEditor(b.dataset.t, 'files')));
  $('fl-rows').querySelectorAll('img').forEach(i => i.onerror = () => { i.replaceWith(Object.assign(document.createElement('span'), {className: 'muted', textContent: '\u25B6'})); });  // no picture of it
  $('fl-rows').querySelectorAll('td.ov-c').forEach(td => td.onclick = () => { pvHide(); guard(() => openMediaEditor(td.dataset.t, 'files', td.dataset.k)); });
  $('fl-rows').querySelectorAll('.ov-s[data-pv]').forEach(d => {
    d.onmouseenter = () => { if (d.querySelector('img')) pvShow(d.dataset.path, `${d.dataset.side}: ${d.dataset.name}`, d.dataset.b2s); };
    d.onmouseleave = pvHide;
  });
  flSelNote();
  $('fl-busy').textContent = MG.running ? '' : MG.error ? 'The check stopped: ' + MG.error : MG.when ? `Checked ${MG.when}` : '';
  $('fl-again').disabled = !!MG.running;
}
$('fl-front').querySelectorAll('button[data-f]').forEach(b => b.onclick = () => { G.front = b.dataset.f; store.setItem('fitter-guide-front', G.front); FL.page = 0; flDraw(); });
$('fl-both').checked = store.getItem('fitter-mm-both') === '1';
$('fl-both').onchange = () => { store.setItem('fitter-mm-both', $('fl-both').checked ? '1' : ''); flDraw(); };
$('fl-big').checked = store.getItem('fitter-ov-big') === '1';
$('fl-big').onchange = () => { store.setItem('fitter-ov-big', $('fl-big').checked ? '1' : ''); flDraw(); };
$('fl-search').oninput = () => { FL.page = 0; flDraw(); };
$('fl-rec-btn').onclick = () => { store.setItem('fitter-fl-rec', (store.getItem('fitter-fl-rec') ?? '0') === '1' ? '0' : '1'); flDraw(); };
$('fl-again').onclick = () => guard(() => loadMediaGrid(true));
$('fl-selall').onclick = () => { flShown().forEach(r => FL_SEL.add(r.table)); flDraw(); };
$('fl-selnone').onclick = () => { FL_SEL.clear(); flDraw(); };
$('fl-fixsel').onclick = () => {
  FX = [];
  const to = G.front === 'popper' ? 'popper' : 'vpx';
  for (const r of (MG ? MG.rows : []).filter(r => FL_SEL.has(r.table)))
    for (const c of mgCells(r)) if (mgState(r, c) === 'copy')
      FX.push({kind: 'bulk', table: r.table, type: c.key, to, text: `${c.key}: copy from ${mgOther()} to ${mgSide()}`});
  fxShow(new Set((MG ? MG.rows : []).filter(r => FL_SEL.has(r.table)).map(r => r.table)).size,
    `Nothing to copy into ${mgSide()} for the tables and types selected. A <blank> has no file on either side: add one in the Editor.`);
};
pagerWire('fl', 'fitter-fl-size', FL, flDraw);
// ---------- Dropping on cells: a file from outside the app, or a picture from another cell of the same table; always asked first
const DROP = {files: store.getItem('fitter-drop-files') !== '0', cells: store.getItem('fitter-drop-cells') !== '0'};
const DZ_MIME = 'application/x-vpxsm', DZ_VPX = ['Playfield', 'Backglass', 'ScoreView', 'Topper', 'Wheel'];
let DZ = null, DZ_N = 0;
$('s-dropfiles').checked = DROP.files; $('s-dropcells').checked = DROP.cells;
$('s-dropfiles').onchange = () => { DROP.files = $('s-dropfiles').checked; store.setItem('fitter-drop-files', DROP.files ? '1' : '0'); };
$('s-dropcells').onchange = () => { DROP.cells = $('s-dropcells').checked; store.setItem('fitter-drop-cells', DROP.cells ? '1' : '0'); };
function dzInfo(el, e) {  // where a drop on this cell would go: {table, types: [{label, vpx, popper}], sides: which boxes exist, side: the one to start with} or {why}
  const z = el.dataset.dz;
  if (z === 'fl') {
    const r = MG && MG.rows.find(x => x.table === el.dataset.t), c = r && r.cells.find(x => x.key === el.dataset.k);
    if (!c) return null;
    const slot = $('fl-both').checked && e.target.closest ? e.target.closest('.ov-s[data-sd]') : null;  // both sides shown: the picture dropped on
    const sd = slot && slot.dataset.sd !== 'both' ? slot.dataset.sd : (G.front === 'popper' ? 'popper' : 'vpx');
    return {table: r.table, types: [{label: c.key, vpx: c.vpx, popper: c.key}], sides: {vpx: !!c.vpx, popper: !!(r.known && MG.popper)}, side: sd};
  }
  if (z === 'ed') {
    const b = ME && ME.blocks.find(x => x.key === el.dataset.b);
    return b ? {table: SWT, types: [{label: b.key, vpx: b.vpx, popper: b.key}], sides: {vpx: !!b.vpx, popper: !!b.target.ok}, side: el.dataset.s} : null;
  }
  if (z === 'gr') {
    const t = el.dataset.dt, gr = guRow(t), sc = gr && ((gr.views && gr.views.screens) || []).find(x => x.id === el.dataset.dc), key = el.dataset.dk;
    if (!sc) return null;
    if (key === 'play' && sc.roles.includes('Playfield')) return {table: t, types: [], why: 'The playfield shows the table while it plays: nothing to add here.'};
    const types = [...new Set((sc[key] || []).map(it => blType(key, it)).filter(Boolean))];
    if (!types.length) return {table: t, types: [], why: 'Nothing can be saved for this screen here.'};
    return {table: t, types: types.map(ty => ({label: ty, vpx: DZ_VPX.includes(ty) ? ty : '', popper: ty})),
      sides: {vpx: true, popper: key !== 'play' && !!(gr.known && G.data && G.data.popper_ok)}, side: key === 'popper' ? 'popper' : 'vpx'};
  }
  return null;
}
const dzKind = e => { const t = e.dataTransfer ? [...e.dataTransfer.types] : []; return t.includes(DZ_MIME) ? 'cell' : t.includes('Files') ? 'file' : ''; };
const dzOn = k => k === 'cell' ? DROP.cells : k === 'file' ? DROP.files : false;
const dzClear = () => document.querySelectorAll('.dz-over').forEach(x => x.classList.remove('dz-over'));
document.addEventListener('dragstart', e => {
  const s = e.target.closest ? e.target.closest('[data-dgt]') : null;
  if (!s) return;
  if (!DROP.cells) { e.preventDefault(); return; }
  e.dataTransfer.setData(DZ_MIME, JSON.stringify({t: s.dataset.dgt, path: s.dataset.path, name: s.dataset.nm}));
  e.dataTransfer.effectAllowed = 'copy';
});
document.addEventListener('dragover', e => {
  const k = dzKind(e); if (!k) return;
  e.preventDefault();  // never let the browser open a dropped file
  const el = e.target.closest ? e.target.closest('[data-dz]') : null;
  dzClear();
  if (el && dzOn(k)) { el.classList.add('dz-over'); e.dataTransfer.dropEffect = 'copy'; } else e.dataTransfer.dropEffect = 'none';
});
document.addEventListener('dragend', dzClear);
document.addEventListener('drop', e => {
  const k = dzKind(e); if (!k) return;
  e.preventDefault(); dzClear();
  const el = e.target.closest ? e.target.closest('[data-dz]') : null;
  if (!el || !dzOn(k)) return;
  const info = dzInfo(el, e);
  if (k === 'file') { const f = e.dataTransfer.files && e.dataTransfer.files[0]; if (f) guard(() => dzOpen({kind: 'file', file: f, info})); return; }
  let src; try { src = JSON.parse(e.dataTransfer.getData(DZ_MIME)); } catch (x) { return; }
  if (info && src.t !== info.table) { banner('A picture can only be copied to a cell of its own table.', 'err'); return; }
  guard(() => dzOpen({kind: 'cell', src, info}));
});
function dzOpen(req) {
  const info = req.info;
  if (!info || !info.types.length) { banner((info && info.why) || 'Nothing can be dropped here.', 'err'); return; }
  DZ = req;
  const isFile = req.kind === 'file';
  $('dz-title').textContent = isFile ? `Add ${req.file.name}?` : `Copy ${req.src.name} here?`;
  $('dz-go').textContent = isFile ? 'Add' : 'Copy';
  $('dz-table').textContent = info.table + (isFile ? ` \u00B7 ${meSize(req.file.size)}` : '');
  $('dz-prev').innerHTML = isFile ? (/\.(png|jpe?g|gif|webp|bmp)$/i.test(req.file.name) ? `<img alt="" src="${URL.createObjectURL(req.file)}">` : '') : `<img alt="" src="${ovThumb(req.src.path)}">`;
  const pic = $('dz-prev').querySelector('img'); if (pic) pic.onerror = () => pic.remove();
  $('dz-type').innerHTML = info.types.map((ty, i) => `<option value="${i}">${esc(ty.label)}</option>`).join('');
  $('dz-type-l').style.display = info.types.length > 1 ? '' : 'none';
  $('dz-vpx').checked = info.side === 'vpx'; $('dz-popper').checked = info.side === 'popper'; $('dz-repl').checked = false;
  $('dz').style.display = 'flex';
  dzSync();
}
async function dzSync() {  // which boxes take the type chosen, and what a copy would do in each
  if (!DZ) return;
  const info = DZ.info, ty = info.types[Number($('dz-type').value) || 0], n = ++DZ_N;
  for (const sd of ['vpx', 'popper']) {
    const ok = info.sides[sd] && ty[sd];
    $('dz-' + sd).disabled = !ok; if (!ok) $('dz-' + sd).checked = false;
  }
  const sides = ['vpx', 'popper'].filter(sd => $('dz-' + sd).checked);
  $('dz-go').disabled = !sides.length;
  if (DZ.kind === 'file') { $('dz-plan').textContent = sides.length ? 'It is added beside a file already there, as (2), unless you tick Replace. Nothing is lost: the old file is kept.' : 'Tick where it goes.'; return; }
  if (!sides.length) { $('dz-plan').textContent = 'Tick where it goes.'; return; }
  $('dz-plan').textContent = 'Checking ...';
  const r = await api('/api/media-plan', {table: info.table, items: sides.map(sd => ({id: sd, file: DZ.src.path, to_side: sd, to_key: ty[sd]}))});
  if (n !== DZ_N || !DZ) return;
  const name = {vpx: 'VPX', popper: 'Popper'}, repl = $('dz-repl').checked;
  $('dz-plan').innerHTML = sides.map(sd => { const p = r.plans[sd]; if (!p) return '';
    return `<div class="${p.ok ? '' : 'warn'}"><b>${name[sd]}</b>: ${esc(!p.ok ? p.error : !p.exists ? `saved as ${p.dest}` : repl ? `replaces ${p.dest} (the old one is kept)` : `added as ${p.extra}, next to ${p.dest}`)}</div>`; }).join('');
  $('dz-go').disabled = sides.some(sd => r.plans[sd] && !r.plans[sd].ok);
}
['dz-type', 'dz-vpx', 'dz-popper', 'dz-repl'].forEach(id => $(id).onchange = () => guard(dzSync));
const dzClose = () => { $('dz').style.display = 'none'; $('dz-prev').innerHTML = ''; DZ = null; };
$('dz-cancel').onclick = dzClose;
$('dz-go').onclick = () => guard(async () => {
  const req = DZ; if (!req) return;
  const ty = req.info.types[Number($('dz-type').value) || 0], sides = ['vpx', 'popper'].filter(sd => $('dz-' + sd).checked), replace = $('dz-repl').checked, table = req.info.table;
  if (!sides.length) return;
  dzClose(); say('drop', req.kind === 'file' ? `Saving ${req.file.name} ...` : 'Copying ...');
  let message = '';
  try {
    if (req.kind === 'file') {
      const targets = sides.map(sd => ({side: sd, key: ty[sd]}));
      const q = `table=${encodeURIComponent(table)}&name=${encodeURIComponent(req.file.name)}&targets=${encodeURIComponent(JSON.stringify(targets))}&replace=${replace ? 1 : 0}&add=${replace ? 0 : 1}`;
      const res = await fetch('/api/media-upload?' + q, {method: 'POST', headers: {'X-Token': TOKEN, 'Content-Type': 'application/octet-stream'}, body: req.file});
      const r = await res.json(); if (!res.ok) throw new Error(r.error || res.statusText);
      message = r.message;
    } else {
      const said = [];
      for (const sd of sides) said.push((await api('/api/media-copy2', {table, file: req.src.path, to_side: sd, to_key: ty[sd], add: !replace, replace})).message);
      message = said.join(' ');
    }
  } finally { say('drop', ''); }
  banner(message + ' Undo last change (in the Editor) takes it back.', 'ok');
  if (CUR_TAB === 'table') await meChanged(); else { await mgOne(table); await atOne(table); }
});
// Inspect first (what needs fixing anywhere), then the Editor (everything about one table, and where it is changed)
const TABS = {all: ['tab-all'], table: ['tab-pick', 'tab-table'], media: ['tab-media'], overview: ['tab-overview'], inspect: ['tab-inspect'], files: ['tab-files'], dmd: ['tab-dmd', 'tab-dmd-results'], setup: ['tab-setup']};
let CUR_TAB = '';
function showTab(t) {
  if (!TABS[t]) t = 'dmd';
  store.setItem('fitter-tab', t); CUR_TAB = t;
  const shown = new Set(TABS[t]);
  Object.entries(TABS).forEach(([k, ids]) => { ids.forEach(id => $(id).style.display = shown.has(id) ? '' : 'none'); $('bar-' + k).className = 'stepbtn' + (k === t ? ' on' : ''); });
  if (t === 'table') { drawEditorHead(); loadScreens(); }
  if (t === 'all') { loadAll(AT_DIRTY); AT_DIRTY = false; }
  if (t === 'media') guard(() => loadMediaGrid(false));
  if (t === 'overview') { loadAll(AT_DIRTY); AT_DIRTY = false; guard(() => loadMediaGrid(false)); ovDraw(); }
  if (t === 'inspect') { loadAll(AT_DIRTY); AT_DIRTY = false; guard(() => loadMediaGrid(false)); inDraw(); }
  if (t === 'files') { guard(() => loadMediaGrid(false)); flDraw(); }
  $('main').style.maxWidth = t === 'inspect' || t === 'files' ? 'none' : '';  // the two new pages use the whole window
  if (t === 'setup') loadChanges();
}

function drawEditorHead() {
  $('ed-rec').innerHTML = recText();
  $('ed-back').style.display = ED_FROM ? '' : 'none'; $('ed-back').textContent = '\u2190 ' + ({media: 'Media Map (old)', overview: 'Overview (old)', inspect: 'Inspect', files: 'Files'}[ED_FROM] || 'Inspect (old)');
  $('sw-table').classList.toggle('empty', !SWT);
  $('sw-none').style.visibility = SWT ? '' : 'hidden';
  $('ed-undo').disabled = !(SW && SW.undo); $('ed-launch').disabled = !SWT;
  $('ed-undo').style.display = $('ed-launch').style.display = CUR_TAB === 'table' ? '' : 'none';
  $('ed-undo-what').textContent = SW && SW.undo ? 'Last change: ' + SW.undo : '';
  ['sw-undo', 'sw-launch', 'lp-undo'].forEach(id => $(id).style.display = 'none');  // one Undo and Launch, at the top
}
$('ed-undo').onclick = () => guard(async () => { await screensFor('/api/screens-undo', {table: SWT}); await loadLoop(); });
$('ed-launch').onclick = () => guard(async () => { const r = await api('/api/launch', {tables: [SWT]}); banner(r.message, 'ok'); });
Object.keys(TABS).forEach(k => $('bar-' + k).onclick = () => showTab(k));
showTab(Object.keys(TABS).includes(store.getItem('fitter-tab')) ? store.getItem('fitter-tab') : 'inspect');
$('sw-apply').onclick = () => guard(() => screensFor('/api/screens-apply', {table: SWT, want: WANT}));
$('sw-reset').onclick = () => guard(() => screensFor('/api/screens-reset', {table: SWT}));
$('sw-undo').onclick = () => guard(() => screensFor('/api/screens-undo', {table: SWT}));
$('sw-launch').onclick = () => guard(async () => { const r = await api('/api/launch', {tables: [SWT]}); banner(r.message, 'ok'); });
async function appUpdate(byHand) {
  try {
    $('chk-btn').disabled = true; $('upd').innerHTML = ''; say('update', 'Checking GitHub for a newer version ...');
    const r = await api('/api/app-update'), m = r.medialoop || {};
    showMediaLoop(m);
    $('upd').innerHTML = r.status === 'current' ? '<span class="ok">\u2713 the newest</span>' : '';
    say('update', r.restart ? r.message : '');
    if (r.status === 'newer') banner(r.message, 'ok');
    else if (byHand || r.status === 'error') banner(r.message + (r.status === 'current' ? ' ' + (m.text || '') : ''), r.status === 'error' || m.newer || m.setup ? 'warn' : 'ok');
    if (r.restart) { const t0 = Date.now(); let down = false; const wait = setInterval(async () => {
      try { const x = await fetch('/', {cache:'no-store'}); if (x.ok && down) { clearInterval(wait); location.reload(); } } catch (e) { down = true; }
      if (Date.now() - t0 > 90000) { clearInterval(wait); banner('The app did not come back within 90 seconds. Start run_screen_manager.bat yourself; if the update did not install, send vpxfitter-update.log from the app\'s folder.', 'err'); }
    }, 1500); }
    else $('chk-btn').disabled = false;
  } catch (e) { say('update', ''); $('upd').textContent = ''; banner(e.message, 'err'); $('chk-btn').disabled = false; }
}
$('chk-btn').onclick = () => appUpdate(true);
$('stop-btn').onclick = () => guard(async () => {
  if (!confirm('Stop VPX Screen Manager? Start run_screen_manager.bat to use it again.')) return;
  await api('/api/quit'); document.querySelectorAll('button').forEach(b => b.disabled = true);
  banner('VPX Screen Manager has stopped. You can close this page; start run_screen_manager.bat to use it again.', 'ok');
});
setInterval(() => api('/api/ping').catch(() => {}), 10000);
api('/api/ping').catch(() => {});
guard(refresh);
guard(async () => { const r = await api('/api/start'); if (r.medialoop) showMediaLoop(r.medialoop); if (r.auto) await appUpdate(false); });
</script></body></html>"""


def self_test() -> None:
    import tempfile
    import urllib.request

    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "VPinballX" / "Tables"
        (t / "Cirqus Voltaire (Bally 1997)" / "medias").mkdir(parents=True)
        (t / "Cirqus Voltaire (Bally 1997)" / "medias" / "(ScoreView) C.mp4").write_bytes(b"x")
        (t / "Cirqus Voltaire (Bally 1997)" / "Cirqus Voltaire (Bally 1997).vpx").write_bytes(b"x")
        (t / "Cirqus Voltaire (Bally 1997)" / "Cirqus Voltaire (Bally 1997).ini").write_bytes(b"[Plugin.MediaLoop]\r\nScoreView.DMD = 19,394,1244,317\r\n")
        a = argparse.Namespace(tables=str(t), dmddevice="", dmd_origin="4480,0", ffmpeg="", vpx_root="", screen=(1280, 720), aspect=None, grow=0,
                               force=False, min_sides=3, only=[], port=0, no_browser=True)
        a.cache_path = Path(td) / "cache.json"
        st = State(a)
        s0 = handle(st, "/api/state", {})
        assert s0["version"] == VERSION and s0["settings"]["tables_ok"] and s0["settings"]["origin_ok"] and s0["rows"] == []
        assert handle(st, "/api/settings", {"adjust": "20", "aspect": "4", "force": True})["settings"]["adjust"] == [20] * 4 and a.aspect == 4.0 and a.force
        handle(st, "/api/settings", {"adjust": [0, 0, 0, 0], "aspect": "", "force": False})
        # a scan in the background, with ffmpeg replaced by a picture with a framed dark box
        W, H = 320, 180
        g = bytearray([200]) * (W * H)
        for (x, y, bw, bh, v) in ((20, 95, 280, 80, 120), (24, 99, 272, 72, 0)):
            for yy in range(y, y + bh):
                for xx in range(x, x + bw):
                    g[yy * W + xx] = v
        real = (core.fm.grab_gray, core.find_ffmpeg)
        core.fm.grab_gray = lambda ff, m, **k: bytes(g)  # type: ignore[assignment]
        core.find_ffmpeg = lambda *x, **k: "ffmpeg"  # type: ignore[assignment]
        try:
            handle(st, "/api/scan", {})
            for _ in range(100):
                if not handle(st, "/api/state", {})["job"]["running"]:
                    break
                time.sleep(0.05)
            s1 = handle(st, "/api/state", {})
            assert not s1["job"]["error"] and len(s1["rows"]) == 1, s1["job"]
            r = s1["rows"][0]
            assert r["new"] == "96,396,1088,288" and r["vpx"] == "19,394,1244,317" and r["do"] and r["preview"].endswith(".png"), r
            try:
                handle(st, "/api/apply", {"tables": []})
                raise AssertionError("an empty apply was accepted")
            except ValueError:
                pass
            out = handle(st, "/api/apply", {"tables": [r["table"]]})
            assert "Applied 1" in out["message"], out
            assert b"ScoreView.DMD = 96,396,1088,288" in (t / "Cirqus Voltaire (Bally 1997)" / "Cirqus Voltaire (Bally 1997).ini").read_bytes()
            s_ap = handle(st, "/api/state", {})["rows"][0]
            assert s_ap["note"] == "applied" and s_ap["applied_at"] and s_ap["applied_match"], s_ap
            assert "Put back 1" in handle(st, "/api/undo", {"tables": [r["table"]]})["message"]
            # a nudge for one table, and the edges of all: the new position follows at once and is saved
            core_file = core.HERE / core.ADJUST_FILE
            had = core_file.read_bytes() if core_file.exists() else None
            try:
                rr = handle(st, "/api/nudge", {"table": r["table"], "adj": [4, 0, 0, -6]})["row"]
                assert rr["new"] == "102,392,1082,292" and rr["adj"] == [4, 0, 0, -6], rr
                assert core.load_table_settings()[r["table"]]["adj"] == [4, 0, 0, -6]
                handle(st, "/api/settings", {"adjust": [1, 1, 1, 1]})
                assert handle(st, "/api/state", {})["rows"][0]["new"] == "101,391,1084,294"
                assert handle(st, "/api/state", {})["settings"]["adjust"] == [1, 1, 1, 1]
                handle(st, "/api/settings", {"adjust": [0, 0, 0, 0]})
                handle(st, "/api/nudge", {"table": r["table"], "adj": [0, 0, 0, 0]})
                assert r["table"] not in core.load_table_settings()
                # a box placed by hand: used as it is (the global edges do not move it), and cleared again
                handle(st, "/api/settings", {"adjust": [5, 5, 5, 5]})
                mr = handle(st, "/api/table", {"table": r["table"], "manual": [10, 20, 300, 80]})["row"]
                assert mr["new"] == "10,20,300,80" and mr["note"] == "placed by hand" and mr["do"], mr
                mr = handle(st, "/api/table", {"table": r["table"], "adj": [1, 0, 0, 0]})["row"]
                assert mr["new"] == "10,19,300,81", mr
                assert core.load_table_settings()[r["table"]]["manual"] == [10, 20, 300, 80]
                mr = handle(st, "/api/table", {"table": r["table"], "manual": None, "adj": [0, 0, 0, 0]})["row"]
                assert mr["new"] == "91,391,1098,298" and not mr["manual"], mr
                handle(st, "/api/settings", {"adjust": [0, 0, 0, 0]})
                # "Use current setting": VPX's position as it is, nothing to write; a drawn box clears it
                ur = handle(st, "/api/table", {"table": r["table"], "use": "vpx"})["row"]
                assert ur["use"] == "vpx" and ur["new"] == ur["vpx"] and ur["vpx"] and not ur["do"] and "10.9" in ur["note"], ur
                ur = handle(st, "/api/table", {"table": r["table"], "manual": [10, 20, 300, 80]})["row"]
                assert ur["use"] == "" and ur["new"] == "10,20,300,80", ur
                ur = handle(st, "/api/table", {"table": r["table"], "use": "", "manual": None})["row"]
                assert ur["new"] == "96,396,1088,288" and ur["note"] == "back to the detected box", ur
                # Detect again with another method: that table is measured again
                rd = handle(st, "/api/table", {"table": r["table"], "method": "frame"})
                assert rd.get("redetected") and rd["row"]["pick"] == "frame", rd
                handle(st, "/api/table", {"table": r["table"], "method": "auto"})
                assert r["table"] not in core.load_table_settings()
                try:
                    handle(st, "/api/nudge", {"table": "nothing", "adj": [1, 1, 1, 1]})
                    raise AssertionError("a nudge for an unscanned table was accepted")
                except ValueError:
                    pass
            finally:
                if had is None:
                    core_file.unlink(missing_ok=True)
                else:
                    core_file.write_bytes(had)
            # the ZIP for a review: the full pictures and the report, not the base pictures
            import io
            import zipfile

            name, data = export_zip(st)
            zn = zipfile.ZipFile(io.BytesIO(data)).namelist()
            assert name.endswith(".zip") and "dmd-fitter-preview/" + core.REPORT in zn and "dmd-fitter-preview/" + r["preview"] in zn, zn
            assert not any("/base/" in n for n in zn), zn
            assert any("/sample/" in n for n in zn), zn
            tname, tdata = export_zip(st, [r["table"]])
            tz = zipfile.ZipFile(io.BytesIO(tdata)).namelist()
            assert tname.startswith("dmd-fitter-troubleshoot-") and "dmd-fitter-troubleshoot/" + core.REPORT in tz and "dmd-fitter-troubleshoot/table-settings.json" in tz, tz
            assert any(n.startswith("dmd-fitter-troubleshoot/sample/") for n in tz) and any(n.startswith("dmd-fitter-troubleshoot/base/") for n in tz), tz
            assert not (core.HERE / "dmd-fitter-preview" / "troubleshoot-report.csv").exists()
            assert len(export_zip(st, ["no such table"])[1]) < 2000
            # the folder ZIPs are saved to: kept between runs, the ZIP written there
            had_set = (core.HERE / APP_SETTINGS).read_bytes() if (core.HERE / APP_SETTINGS).exists() else None
            try:
                try:
                    handle(st, "/api/export-save", {"tables": [r["table"]]})
                    raise AssertionError("saved without a folder")
                except ValueError:
                    pass
                sd = Path(td) / "saves"
                sd.mkdir()
                assert handle(st, "/api/settings", {"save_dir": str(sd)})["settings"]["save_dir_ok"]
                assert load_app_settings()["save_dir"] == str(sd)
                sv = handle(st, "/api/export-save", {"tables": [r["table"]]})
                assert Path(sv["path"]).parent == sd and Path(sv["path"]).read_bytes()[:2] == b"PK", sv
                handle(st, "/api/settings", {"save_dir": ""})
                assert not handle(st, "/api/start", {})["auto"]  # off the internet unless asked
                assert handle(st, "/api/settings", {"check_at_start": True})["settings"]["check_at_start"]
                handle(st, "/api/settings", {"check_at_start": False})
                # what you choose is kept for the next start: App config values and the page's filters
                handle(st, "/api/settings", {"screen": "1920x1080", "force": True, "aspect": "4"})
                handle(st, "/api/pref", {"key": "fitter-search", "value": "godz"})
                kept = State(argparse.Namespace(**{**vars(st.a), "screen": (1280, 720), "force": False, "aspect": None}))
                assert kept.a.screen == (1920, 1080) and kept.a.force and kept.a.aspect == 4 and kept.app["ui"]["fitter-search"] == "godz", kept.app
                handle(st, "/api/settings", {"screen": "", "force": False, "aspect": ""})
                assert not load_app_settings().get("config"), load_app_settings()
            finally:
                if had_set is None:
                    (core.HERE / APP_SETTINGS).unlink(missing_ok=True)
                else:
                    (core.HERE / APP_SETTINGS).write_bytes(had_set)
            rep_text = zipfile.ZipFile(io.BytesIO(data)).read("dmd-fitter-preview/" + core.REPORT).decode()
            assert "adjust this table" in rep_text and r["table"] in rep_text
            assert b"19,394,1244,317" in (t / "Cirqus Voltaire (Bally 1997)" / "Cirqus Voltaire (Bally 1997).ini").read_bytes()
            try:
                handle(st, "/api/launch", {"tables": ["../evil"]})
                raise AssertionError("a folder outside Tables was launched")
            except ValueError:
                pass

            # the real server: the page, a preview, the token check
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(st, PAGE))
            port = httpd.server_address[1]
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            try:
                page = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode()  # noqa: S310
                assert st.token in page and "__TOKEN__" not in page and "VPX Screen Manager" in page
                assert "__LOGO__" not in page and "data:image/png;base64,iVBOR" in page and f">v{VERSION}<" in page
                img = urllib.request.urlopen(f"http://127.0.0.1:{port}/preview/{urllib.request.quote(r['preview'])}").read()  # noqa: S310
                assert img.startswith(b"\x89PNG")
                img = urllib.request.urlopen(f"http://127.0.0.1:{port}/preview/base/{urllib.request.quote(r['preview'])}").read()  # noqa: S310
                assert img.startswith(b"\x89PNG")
                z = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export.zip?t={st.token}").read()  # noqa: S310
                assert z[:2] == b"PK"
                q = urllib.request.quote(json.dumps([r["table"]]))
                z1 = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export.zip?t={st.token}&tables={q}").read()  # noqa: S310
                assert z1[:2] == b"PK" and len(z1) < len(z) + 10**6
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export.zip?t=wrong")  # noqa: S310
                    raise AssertionError("the export without the token was served")
                except urllib.error.HTTPError as exc:
                    assert exc.code == 403
                for bad in ("/preview/..%2Fx.png", "/preview/nothere.png"):
                    try:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}{bad}")  # noqa: S310
                        raise AssertionError("served " + bad)
                    except urllib.error.HTTPError as exc:
                        assert exc.code == 404
                # /media: a file under the Tables folder, whole or by Range; nothing else, and not without the token
                wheel = t / "Cirqus Voltaire (Bally 1997)" / "medias" / "(Wheel) C.png"
                wheel.write_bytes(b"0123456789")
                base = f"http://127.0.0.1:{port}/media?t={st.token}&p="
                got = urllib.request.urlopen(base + urllib.request.quote(str(wheel)))  # noqa: S310
                assert got.read() == b"0123456789" and got.headers["Content-Type"] == "image/png" and got.headers["Accept-Ranges"] == "bytes"
                part = urllib.request.urlopen(urllib.request.Request(base + urllib.request.quote(str(wheel)), headers={"Range": "bytes=2-5"}))  # noqa: S310
                assert part.status == 206 and part.read() == b"2345" and part.headers["Content-Range"] == "bytes 2-5/10"
                for url, code in ((base + urllib.request.quote(str(t / "Cirqus Voltaire (Bally 1997)" / "Cirqus Voltaire (Bally 1997).vpx")), 404),
                                  (base + urllib.request.quote(str(t / ".." / "x.png")), 404), (base.replace(st.token, "wrong") + urllib.request.quote(str(wheel)), 403)):
                    try:
                        urllib.request.urlopen(url)  # noqa: S310
                        raise AssertionError("served " + url)
                    except urllib.error.HTTPError as exc:
                        assert exc.code == code, (url, exc.code)
                try:
                    urllib.request.urlopen(urllib.request.Request(base + urllib.request.quote(str(wheel)), headers={"Range": "bytes=50-"}))  # noqa: S310
                    raise AssertionError("an impossible range was served")
                except urllib.error.HTTPError as exc:
                    assert exc.code == 416
                assert handle(st, "/api/media-poster", {"path": str(wheel)})["path"] == str(wheel.resolve())
                # /thumb: the picture itself when ffmpeg cannot shrink it; nothing outside the folders
                small = f"http://127.0.0.1:{port}/thumb?t={st.token}&p="
                assert urllib.request.urlopen(small + urllib.request.quote(str(wheel))).read() == b"0123456789"  # noqa: S310
                for url in (small + urllib.request.quote(str(t.parent / "x.png")), f"http://127.0.0.1:{port}/thumb?t={st.token}&b2s=.."):
                    try:
                        urllib.request.urlopen(url)  # noqa: S310
                        raise AssertionError("served " + url)
                    except urllib.error.HTTPError as exc:
                        assert exc.code == 404, (url, exc.code)
                try:
                    handle(st, "/api/media-poster", {"path": str(t.parent / "nothere.png")})
                    raise AssertionError("a poster for a file outside the folders")
                except ValueError:
                    pass
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/state", data=b"{}", method="POST")
                try:
                    urllib.request.urlopen(req)  # noqa: S310
                    raise AssertionError("a POST without the token was accepted")
                except urllib.error.HTTPError as exc:
                    assert exc.code == 403
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/state", data=b"{}", method="POST", headers={"X-Token": st.token})
                assert json.loads(urllib.request.urlopen(req).read())["version"] == VERSION  # noqa: S310
            finally:
                httpd.shutdown()
        finally:
            core.fm.grab_gray, core.find_ffmpeg = real  # type: ignore[assignment]
    print("fitter_ui self-test passed")


if __name__ == "__main__":
    self_test()
