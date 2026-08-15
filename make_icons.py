import os
from PIL import Image, ImageDraw

def create_panchayat_icon():
    # फ़ोल्डर बनाना (यदि मौजूद न हो)
    os.makedirs(os.path.join('static', 'images'), exist_ok=True)

    size = (512, 512)
    # पारदर्शी बैकग्राउंड
    img = Image.new('RGBA', size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    # 1. मुख्य बैकग्राउंड वृत्त (रॉयल ब्लू कलर)
    draw.ellipse((16, 16, 496, 496), fill='#1565c0')

    # 2. इनर गोल्ड रिंग (सजावटी बॉर्डर)
    draw.ellipse((30, 30, 482, 482), outline='#ffb300', width=8)
    draw.ellipse((42, 42, 470, 470), outline='#ffffff', width=2)

    # 3. पंचायत भवन की छत (त्रिभुज - Triangle Dome)
    draw.polygon([(150, 205), (256, 130), (362, 205)], fill='#ffffff')
    draw.polygon([(160, 205), (256, 140), (352, 205)], fill='#e3f2fd')

    # 4. ध्वज स्तंभ एवं तिरंगा (Flag & Pole)
    draw.rectangle((254, 85, 258, 130), fill='#ffb300') # खंभा
    # केसरिया, सफेद, हरा ध्वज
    draw.polygon([(258, 85), (295, 93), (258, 101)], fill='#ff9933')
    draw.polygon([(258, 101), (295, 109), (258, 117)], fill='#138808')

    # 5. छत की बीम (Architrave)
    draw.rounded_rectangle((140, 205, 372, 222), radius=4, fill='#ffffff')

    # 6. भवन के 4 स्तंभ (Pillars)
    pillars = [
        (165, 222, 192, 335),
        (215, 222, 242, 335),
        (270, 222, 297, 335),
        (320, 222, 347, 335)
    ]
    for p in pillars:
        draw.rounded_rectangle(p, radius=3, fill='#ffffff')
        # पिलर पर शैडो डिटेल
        draw.rectangle((p[0]+4, p[1], p[2]-4, p[3]), fill='#bbdefb')

    # 7. सीढ़ियां (Base Steps)
    draw.rounded_rectangle((135, 335, 377, 355), radius=3, fill='#ffffff')
    draw.rounded_rectangle((115, 355, 397, 375), radius=4, fill='#e0e0e0')
    draw.rounded_rectangle((95, 375, 417, 398), radius=5, fill='#ffffff')

    # 512x512 आइकन सेव करें
    icon_512_path = os.path.join('static', 'images', 'icon-512.png')
    img.save(icon_512_path, 'PNG')
    print(f"✅ 512x512 आइकन बन गया: {icon_512_path}")

    # 192x192 आइकन में रीसाइज करके सेव करें
    img_192 = img.resize((192, 192), Image.Resampling.LANCZOS)
    icon_192_path = os.path.join('static', 'images', 'icon-192.png')
    img_192.save(icon_192_path, 'PNG')
    print(f"✅ 192x192 आइकन बन गया: {icon_192_path}")

    print("\n🎉 दोनों ऐप आइकन सफलतापूर्वक तैयार हो चुके हैं!")

if __name__ == '__main__':
    create_panchayat_icon()