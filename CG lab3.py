import numpy as np
from PIL import Image, ImageOps


# background color
img_mat = np.zeros((2000, 2000, 3), dtype=np.uint8)
for i in range(2000):
    for j in range(2000):
        img_mat[i, j] = [128 + 127*np.sin(i/50 + j/100),
                         128 + 127*np.sin(i/70 + j/80 + 2),
                         128 + 127*np.sin(i/90 + j/60 + 4)]  # very chill

# not very useful


def draw_line(img_mat, x0, y0, x1, y1, color):
    xchange = False
    if (abs(x0-x1) < abs(y0 - y1)):
        x0, y0 = y0, x0
        x1, y1 = y1, x1
        xchange = True

    if (x0 > x1):
        x0, x1 = x1, x0
        y0, y1 = y1, y0
    y = y0
    dy = 2*abs(y1-y0)
    derror = 0
    y_update = 1 if y1 > y0 else -1

    for x in range(x0, x1):
        if (xchange):
            img_mat[x, y] = color
        else:
            img_mat[y, x] = color
        derror += dy
        if (derror > (x1-x0)):
            derror -= 2*(x1-x0)
            y += y_update

# parsing ne est'


def read_obj_data(file):
    vertices = []
    poligons = []
    for s in file:
        s_list = s.split()
        if (s_list[0] == 'v'):
            vertices.append(
                [float(s_list[1]), float(s_list[2]), float(s_list[3])])
        if (s_list[0] == 'f'):
            poligons.append([int(s_list[1].split(
                '/')[0]), int(s_list[2].split('/')[0]), int(s_list[3].split('/')[0])])
    return vertices, poligons

# finction de povoroto


def el_rotation(rt_x, rt_y, rt_z):
    Rx = np.array([[1, 0, 0], [0, np.cos(rt_x), np.sin(rt_x)],
                  [0, -np.sin(rt_x), np.cos(rt_x)]])
    Ryy = np.array([[np.cos(rt_y), 0, np.sin(rt_y)], [
                   0, 1, 0], [-np.sin(rt_y), 0, np.cos(rt_y)]])
    Rzzz = np.array([[np.cos(rt_z), np.sin(rt_z), 0],
                    [-np.sin(rt_z), np.cos(rt_z), 0], [0, 0, 1]])

    R = Rx @ Ryy @ Rzzz
    return R


def dvizh(R, vertices):
    for i in range(len(vertices)):
        vertices[i] = R@vertices[i] + [0, -0.01, 1]


def baricentric(x, y, x0,  y0, x1, y1, x2, y2):
    lambda0 = ((x - x2) * (y1 - y2) - (x1 - x2) * (y - y2)) / \
        ((x0 - x2) * (y1 - y2) - (x1 - x2) * (y0 - y2))
    lambda1 = ((x0 - x2) * (y - y2) - (x - x2) * (y0 - y2)) / \
        ((x0 - x2) * (y1 - y2) - (x1 - x2) * (y0 - y2))
    lambda2 = 1.0 - lambda0 - lambda1
    return [lambda0, lambda1, lambda2]


def to_draw(vertices, poligons, n):
    # передаем уже повернутые координаты
    for k in range(len(poligons)):
        x0 = vertices[poligons[k][0]-1][0]
        y0 = vertices[poligons[k][0]-1][1]
        z0 = vertices[poligons[k][0]-1][2]
        x1 = vertices[poligons[k][1]-1][0]
        y1 = vertices[poligons[k][1]-1][1]
        z1 = vertices[poligons[k][1]-1][2]
        x2 = vertices[poligons[k][2]-1][0]
        y2 = vertices[poligons[k][2]-1][1]
        z2 = vertices[poligons[k][2]-1][2]

        pain(n, x0, y0, z0, x1, y1, z1, x2, y2, z2)


def fminmax(a1, a2, a3):
    fmax = max(a1, a2, a3)
    fmin = min(a1, a2, a3)
    if (fmax < 0):
        fmax = 0
    if (fmin < 0):
        fmin = 0
    return [int(fmin), int(fmax)]


def normal(a0, a1, a2):
    n = np.cross([a1[0]-a2[0], a1[1]-a2[1], a1[2]-a2[2]],
                 [a1[0]-a0[0], a1[1]-a0[1], a1[2]-a0[2]])
    normal = n/np.linalg.norm(n)
    l = [0, 0, 1]
    hjgjk = np.dot(normal, l)
    return hjgjk


def pain(n, x0, y0, z0, x1, y1, z1, x2, y2, z2):
    rost = img_mat.shape[0] * 0.5
    jir = img_mat.shape[1] * 0.5

    x0s = x0*n/z0 + jir
    x1s = x1*n/z1 + jir
    x2s = x2*n/z2 + jir
    y0s = y0*n/z0 + rost
    y1s = y1*n/z1 + rost
    y2s = y2*n/z2 + rost
    xs = fminmax(x0s, x1s, x2s)
    ys = fminmax(y0s, y1s, y2s)
    norm = normal([x0, y0, z0], [x1, y1, z1], [x2, y2, z2])
    if (norm > 0):
        return
    for x in range(xs[0], xs[1]+1):
        for y in range(ys[0], ys[1]+1):
            [l1, l2, l3] = baricentric(x, y, x0s, y0s, x1s, y1s, x2s, y2s)
            if (l1 >= 0 and l2 >= 0 and l3 >= 0):
                zz = l1*z0 + l2*z1 + l3*z2
                if (zz < zbuf[y, x]):
                    img_mat[y, x] = [((-255*norm)), (y+x)**norm %
                                     256, 0]  # painting
                    # ((-255*norm)+x)//7, (y+x)**norm%256 ,(x*(y+100))//2%256
                    zbuf[y, x] = zz


file1 = open('model_1.obj')
vertices, poligons = read_obj_data(file1)
R = el_rotation(0, 3.41, 0)
dvizh(R, vertices)
zbuf = np.full((2000, 2000), np.inf)
to_draw(vertices, poligons, 10000)

img = Image.fromarray(img_mat, mode='RGB')
img = ImageOps.flip(img)
img.save('img.png')
