"""The only approved BoorsData images, in Telegram order."""

def names(label):
    return ['07-Classic_Elliott.jpg', '08-Trend.jpg', '09-MultiDegree.jpg']


def package(rows, label, target):
    from io import BytesIO
    from PIL import Image
    from boors import classic, trend, multidegree
    if not label or any(c in label for c in '/\\\r\n\0'):
        raise ValueError('Unsafe symbol')
    symbol = 'AHROM' if label == 'اهرم' else label
    target.mkdir(parents=True)
    a, b, c = [target / name for name in names(label)]
    with BytesIO() as buffer:
        buffer.name = 'classic.png'
        classic.render(rows, symbol, buffer)
        buffer.seek(0)
        snapshot = trend.snapshot(rows, symbol, buffer)
        buffer.seek(0)
        with Image.open(buffer) as image:
            image.convert('RGB').save(a, quality=95, optimize=True)
    with trend.draw(snapshot) as image:
        image.save(b, quality=95, optimize=True)
    with multidegree.draw(rows, symbol) as image:
        image.save(c, quality=95, optimize=True)
