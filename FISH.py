import numpy as np
import time
from PIL import Image, ImageOps

start_time = time.time()
# Создание холста для изображения размером 2000x2000 пикселей
img_mat = np.zeros((2000, 2000, 3), dtype=np.uint8)

# Создание фона
for i in range(2000):
    for j in range(2000):
        img_mat[i, j] = [i//32, j//32, (i+j)//24]


def read_obj_data(file):
    vertices = []  # вершины
    poligons = []  # полигоны (треугольники)
    for s in file:
        s_list = s.split()
        if (s_list[0] == 'v'):
            vertices.append(
                [float(s_list[1]), float(s_list[2]), float(s_list[3])])
        if (s_list[0] == 'f'):
            poligons.append([int(s_list[1].split(
                '/')[0]), int(s_list[2].split('/')[0]), int(s_list[3].split('/')[0])])
    return vertices, poligons

# Алгоритм Брезенхема для рисования линии - не используется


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

# Создание матрицы поворота по осям X, Y, Z


def rotation(rt_x, rt_y, rt_z):
    Rx = np.array([[1, 0, 0], [0, np.cos(rt_x), np.sin(rt_x)],
                  [0, -np.sin(rt_x), np.cos(rt_x)]])
    Ry = np.array([[np.cos(rt_y), 0, np.sin(rt_y)], [
                  0, 1, 0], [-np.sin(rt_y), 0, np.cos(rt_y)]])
    Rz = np.array([[np.cos(rt_z), np.sin(rt_z), 0],
                  [-np.sin(rt_z), np.cos(rt_z), 0], [0, 0, 1]])

    R = Rx @ Ry @ Rz

    return R

# Применение преобразований (поворот и смещение) к вершинам


def apply_transformations(R, vertices):

    for i in range(len(vertices)):
        vertices[i] = R@vertices[i] + [1, -2, 5]

# Вычисление барицентрических координат для точки (x,y) относительно треугольника


def barycentric_coords(x, y, x0, y0, x1, y1, x2, y2):

    denominator = (x0 - x2) * (y1 - y2) - (x1 - x2) * (y0 - y2)
    if denominator == 0:
        return [1, 1, 1]

    lambda0 = ((x - x2) * (y1 - y2) - (x1 - x2) * (y - y2)) / denominator
    lambda1 = ((x0 - x2) * (y - y2) - (x - x2) * (y0 - y2)) / denominator
    lambda2 = 1.0 - lambda0 - lambda1

    return [lambda0, lambda1, lambda2]

# Основная функция отрисовки 3D-модели


def render_model(vertices, poligons, n):

    for k in range(len(poligons)):
        # Получение координат вершин треугольника
        x0 = vertices[poligons[k][0]-1][0]
        y0 = vertices[poligons[k][0]-1][1]
        z0 = vertices[poligons[k][0]-1][2]
        x1 = vertices[poligons[k][1]-1][0]
        y1 = vertices[poligons[k][1]-1][1]
        z1 = vertices[poligons[k][1]-1][2]
        x2 = vertices[poligons[k][2]-1][0]
        y2 = vertices[poligons[k][2]-1][1]
        z2 = vertices[poligons[k][2]-1][2]

        pain_triangle(n, x0, y0, z0, x1, y1, z1, x2, y2, z2, [0, 200, 200])

# Вычисление минимального и максимального значения с ограничением снизу нулем


def get_bounds(a1, a2, a3):
    fmax = max(a1, a2, a3)
    fmin = min(a1, a2, a3)
    if (fmax < 0):
        fmax = 0
    if (fmin < 0):
        fmin = 0
    return [int(fmin), int(fmax)]

# Вычисление нормали к треугольнику и косинуса угла с направлением взгляда


def normal(a0, a1, a2):

    n = np.cross([a1[0]-a2[0], a1[1]-a2[1], a1[2]-a2[2]],
                 [a1[0]-a0[0], a1[1]-a0[1], a1[2]-a0[2]])

    normal_vec = n / np.linalg.norm(n)
    view_dir = [0, 0, 1]  # направление взгляда (по оси Z)
    cos_angle = np.dot(normal_vec, view_dir)
    return cos_angle

# Цвет пикселя


def get_color(x, y, cos_angle):
    contrast = cos_angle ** 3  # Кубическое усиление контраста

    # Красный канал - сильно зависит от угла
    r = max(0, min(255, int(-255 * contrast)))

    # Зеленый канал - паттерн + угол
    g = max(0, min(255, int((y + x) ** abs(contrast) % 256)))

    # Синий канал - добавляем глубину и зависимость от координат
    b = max(0, min(255, int(128 * abs(contrast) + (x * y) % 128)))

    return [r, g, b]

# Отрисовка одного треугольника с учетом перспективы и z-буфера


def pain_triangle(n, x0, y0, z0, x1, y1, z1, x2, y2, z2, color):

    # Центр изображения для смещения
    center_y = img_mat.shape[0] * 0.5
    center_x = img_mat.shape[1] * 0.5

    # Проекция вершин на экран с перспективой
    x0s = x0 * n / z0 + center_x
    x1s = x1 * n / z1 + center_x
    x2s = x2 * n / z2 + center_x
    y0s = y0 * n / z0 + center_y
    y1s = y1 * n / z1 + center_y
    y2s = y2 * n / z2 + center_y

    # Определение ограничивающего прямоугольника для треугольника
    x_bounds = get_bounds(x0s, x1s, x2s)
    y_bounds = get_bounds(y0s, y1s, y2s)

    # Вычисление нормали для отбраковки невидимых граней
    cos_angle = normal([x0, y0, z0], [x1, y1, z1], [x2, y2, z2])

    # Отбраковка задних граней
    if cos_angle > 0:
        return

    # Растеризация треугольника
    for x in range(x_bounds[0], x_bounds[1] + 1):
        for y in range(y_bounds[0], y_bounds[1] + 1):
            [l1, l2, l3] = barycentric_coords(
                x, y, x0s, y0s, x1s, y1s, x2s, y2s)
            if l1 >= 0 and l2 >= 0 and l3 >= 0:
                # Интерполяция z-координаты
                z_interpolated = l1 * z0 + l2 * z1 + l3 * z2
                # Проверка z-буфера
                if z_interpolated < zbuf[y, x]:
                    img_mat[y, x] = get_color(x, y, cos_angle)
                    zbuf[y, x] = z_interpolated


# Основная программа
file1 = open('Cod.obj')
vertices, poligons = read_obj_data(file1)

# Применение поворота и смещения
R = rotation(0, 3.41, 0)
apply_transformations(R, vertices)

# Инициализация z-буфера
zbuf = np.full((2000, 2000), np.inf)

# Отрисовка модели
render_model(vertices, poligons, 2000)

end_time = time.time()
excecution_time = end_time - start_time
print(f"Время выполнения программы {excecution_time}")

# Сохранение изображения
img = Image.fromarray(img_mat, mode='RGB')
img = ImageOps.flip(img)  # Отражаем по вертикали
img.save('img.png')

file1.close()
