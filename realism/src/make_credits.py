"""Write references/CREDITS.md from the provenance files. Usage: make_credits.py"""
import json, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'references')
o = ['# 参考照片署名\n', '照片只用于观察和量取比例，没有用作模型贴图。各自保留原授权。由 `src/make_credits.py` 生成。\n']
for d, t in (('L-series', 'L01–L11'), ('streetview', '街景')):
    p = f'{R}/{d}/provenance.json'
    if not os.path.exists(p): o.append(f'\n## {t}\n\n尚未下载。\n'); continue
    r = json.load(open(p)); o.append(f'\n## {t}（{len(r)} 张）\n\n|文件|内容|作者|授权|来源|尺寸|\n|---|---|---|---|---|---|\n')
    for x in r: c = lambda k: str(x.get(k, '') or '').replace('|', '/').replace('\n', ' '); o.append(f"|`{c('path')}`|{c('subject')}|{c('author')}|[{c('license')}]({c('license_url')})|[原页]({c('source')})|{c('stored')}|\n")
open(f'{R}/CREDITS.md', 'w').write(''.join(o)); print('ok')
