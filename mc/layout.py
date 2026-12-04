"""Presentation geometry only; no game logic or capture changes."""
KRAKERMAN_VIEW = (310/1920, 63/1080, 1296/1920, 955/1080)
CUSTOM_VIEW = (0.16, 0.12, 0.68, 0.76)


def fitted_rect(width, height, ratio):
    w = max(1, min(width, round(height * ratio)))
    h = max(1, min(height, round(w / ratio)))
    return ((width-w)//2, (height-h)//2, w, h)


def bezel_rects(width, height, image_size, view):
    """Letterbox the artwork, then map its original MAME screen bounds."""
    x, y, w, h = fitted_rect(width, height, image_size[0]/image_size[1])
    left, top, vw, vh = view
    x0, y0 = x+round(w*left), y+round(h*top)
    x1, y1 = x+round(w*(left+vw)), y+round(h*(top+vh))
    return (x,y,w,h), (x0,y0,max(1,x1-x0),max(1,y1-y0))
