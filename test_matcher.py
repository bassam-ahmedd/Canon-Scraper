from matcher import parse, same_product, compare
def m(a, b): return same_product(parse(a), parse(b))
assert m("Canon EOS R50 Mirrorless Camera with RF-S 18-45mm f/4.5-6.3 IS STM Lens, Black", "Canon EOS R50 Camera + RF-S18-45mm IS STM Kit")
assert m("Canon EOS R6 Mark II Body", "Canon R6 MK II Mirrorless Camera Body Only")
assert not m("Canon EOS R6 Mark II Body", "Canon EOS R6 Mark III Body")
assert not m("Canon EOS R6 Mark II Body", "Canon EOS R6 Body")
assert not m("Canon EOS R50 Body", "Canon EOS R50 V Body")
assert not m("Canon EOS R5 Body", "Canon EOS R50 Body")
assert not m("Canon EOS R50 Body", "Canon EOS R50 with RF-S 18-45mm Lens")
assert not m("Canon EOS R10 18-45mm", "Canon EOS R10 18-45mm + 55-210mm Twin Kit")
assert not m("Canon EOS R8 RF 24-50mm", "Canon EOS R8 RF 24-105mm")
assert not m("Canon EOS R6 Mark II RF 24-105mm f/4 L", "Canon EOS R6 Mark II RF 24-105mm f/4-7.1")
assert not m("Canon EOS R50 18-45mm White", "Canon EOS R50 18-45mm Black")
assert not m("Canon EOS R50 18-45mm Creator Kit", "Canon EOS R50 18-45mm")
assert not m("Canon PowerShot G7 X Mark III", "Canon PowerShot G7 X Mark II")
assert m("Canon PowerShot V1 Camera", "Canon Powershot V1 Digital Camera Black")
assert m("Canon EOS 250D DSLR with 18-55mm Lens", "Canon 250D 18-55mm DSLR Camera")
assert parse("Canon PIXMA Printer TS3440") is None
assert parse("Canon RF 50mm f/1.8 STM Lens") is None
assert parse("Canon Control Ring Mount Adapter EF-EOS R") is None
assert parse("Canon BG-R10 Battery Grip fo EOS R5 and R6") is None
assert parse("Neewer CA057 Rotatable Camera Lens Collar For Canon R5 R5C") is None
assert parse("Canon EOS R5 Camera with Mount Adapter")
assert not m("Canon EOS R5 C Cinema Camera", "Canon EOS R5 Body")
assert not m("Canon EOS RP Body", "Canon EOS R Body")
assert not m("Canon EOS R5 Mark II Camera", "Canon EOS R5 Mark II + RF 24-105 Lens")
assert not m("canon eos 2000d 18 55 is 75 300 dc", "Canon EOS 2000D kit with18-55 24MP")
assert not m("canon eos 2000d 18 55 is", "Canon EOS 2000D (NIS) with 18 - 55 mm NIS Lens")
assert not m("canon powershot g7 x mark iii bl vlogger kit", "Canon PowerShot G7X Mark III")
assert m("canon eos r50 bk rfs18 45 s eu26", "Canon EOS R50 RF-S18-45mm F4.5-6.3 IS STM Lens Kit (EOSR50-18-45)")
assert m("canon eos r10 rf s18 150 is stm eu26", "Canon EOS R10 RF-S18-150mm F3.5-6.3 IS STM Lens Kit (EOS R10-18-150)")
# 24-105 comes in two versions: without it on both sides the match is not proven
assert compare(parse("Canon EOS R5 Mark II with 24-105mm Lens"),
               parse("Canon EOS R5 (Mark II) Camera, with 24 - 105 mm Lens"))[0] == "review"
assert m("canon eos r6 mark iii with rf 24 105 f4 l is usm", "Canon EOS R6 Mark III RF 24-105mm f/4 Kit")
assert not m("canon eos r6 mark ii v5 rf24 105 f4 7 1 is stm", "Canon EOS R6 Mark II with RF24-105mm F4 L IS USM Lens")
assert not m("Canon EOS R6 Mark III RF 24-105mm L IS USM", "Canon EOS R6 Mark III RF 24-105mm IS STM")
assert not m("Canon PowerShot V1", "Canon PowerShot V10 Vlogging Camera")
print("all matcher tests passed")
