"""RGBA cut-outs for props whose background BiRefNet kept: brightness/colour key + hole fill + largest blob.
-- <in.png> <out.png> <vmin>"""
import sys
import numpy as np
import cv2
src, dst, vmin = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = cv2.imread(src)
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
bg = np.array([28, 20, 20], np.float32)                     # the pad colour crops.py uses (BGR)
far = np.linalg.norm(im.astype(np.float32) - bg, axis=2) > 12
m = ((hsv[..., 2] > vmin * 255) & far).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
m = (lab == keep).astype(np.uint8)
cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
if len(sys.argv) > 4 and sys.argv[4] == "hull":   # brim underside is as dark as the backdrop: take the convex outline
    cnts = [cv2.convexHull(np.vstack(cnts))]
m = np.zeros_like(m); cv2.drawContours(m, cnts, -1, 1, -1)   # fill holes
m = cv2.GaussianBlur(m.astype(np.float32), (5, 5), 0)
rgba = np.dstack([im, (m * 255).astype(np.uint8)])
cv2.imwrite(dst, rgba)
print(dst, "coverage", round(float(m.mean()), 3))
