"""Loading pictures of the viewer, made from the final renders. Usage: 7_posters.py <out dir>"""
import os, sys, cv2
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for zone, shot in dict(circus='hero', quadrant='quadrant2', selfridges='selfridges').items():
    im = cv2.imread(f'{here}/renders/day/{shot}.jpg'); cv2.imwrite(f'{sys.argv[1]}/poster_{zone}.jpg', cv2.resize(im, (1600, 900), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 80])
