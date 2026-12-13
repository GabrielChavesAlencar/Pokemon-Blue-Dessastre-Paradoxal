"""First Budew Hotel native page design; no production map assignments."""
HOTEL_SLOT=7102  # Only after registry + Data + fixed transfers + PBS audit.
ARENA_SLOT=7103  # Separate next ceremony phase; never mounts the Kabu mission.
HOTEL_DOOR_CAP=(13,20)
HOTEL_DOOR_APPROACH=(13,19)
CITY_HOTEL_CAP=(45,11)
CITY_HOTEL_APPROACH=(45,12)
HOTEL={
    "lore":(7332,(12,11),(12,12),8,"trainer_BLUE_GALAR_SONIA_QA"),
    "yell_a":(7333,(10,13),(10,14),8,"BlueGalarYellAQA"),
    "yell_b":(7334,(16,13),(16,14),8,"BlueGalarYellBQA"),
    "yell_multi":(7335,(13,13),(13,14),8,"BlueGalarYellAQA"),
    "marnie":(7336,(15,12),(15,13),8,"BlueGalarMarnieQA"),
    "desk":(7337,(13,4),(13,5),8,"BlueGalarMotostokeClerkQA"),
}
# No actor is a wild-encounter producer or auto trainer sight event.
# The chapter wrapper binds authorized Action IDs and verifies that the
# loaded event list still points to the true native first-night role.
def story_events(pages,check,reach,raw,role):
    authored={}
    for action,(id_,cap,stand,face,graphic) in HOTEL.items():
        check(reach(raw,role,cap,stand,face),
              "approved lobby geometry does not have a legal native actor position: "+action)
        cmd=("BlueGalarBudewFirstNight.active&.interact(:%s,self)"%action).encode()
        authored[id_]=pages.action(id_,*cap,"GALAR_BUDEW_"+action.upper(),
             [pages.cmd(355,0,cmd),pages.cmd(0,0)],graphic)
    return authored

def fallback_cast():
    # Temporary scratch-graphics only. Replace with actual credited source
    # if the exact native candidate already contains the approved cast.
    from PIL import Image,ImageDraw
    from io import BytesIO
    result={}
    palettes={
        "BlueGalarYellAQA":("#313044","#d94889","#975849","#191d2b"),
        "BlueGalarYellBQA":("#2e2937","#d65d9a","#ab6558","#232639"),
        "BlueGalarMarnieQA":("#211e2b","#ba4b93","#c88870","#50364d"),
    }
    for name,(hair,trim,skin,coat) in palettes.items():
        sheet=Image.new("RGBA",(128,128))
        for pose in range(4):
            for step in range(4):
                sprite=Image.new("RGBA",(32,32))
                d=ImageDraw.Draw(sprite)
                d.ellipse((8,26,24,31),fill=(30,31,42,100))
                off=(0,-1,0,1)[step]
                d.rectangle((10+off,24,14+off,29),fill=coat,outline="#241927")
                d.rectangle((17-off,24,21-off,29),fill=coat,outline="#241927")
                d.polygon([(10,16),(22,16),(25,24),(7,24)],fill=coat,outline="#1b1925")
                d.line((11,18,14,23),fill=trim,width=2)
                d.line((20,17,23,21),fill=trim,width=2)
                d.rounded_rectangle((9,6,22,17),radius=4,fill=skin,outline="#413242")
                d.polygon([(7,10),(8,5),(12,2),(20,3),(24,8),(23,11),(17,8),(11,10)],
                          fill=hair,outline="#211e26")
                if name=="BlueGalarMarnieQA":
                    d.polygon([(20,4),(27,4),(26,11),(23,14),(20,11)],fill=hair,outline="#211e26")
                else:
                    d.line((10,5,20,6),fill=trim,width=2)
                if pose!=3:
                    for pt in ((12,13),(19,13)) if pose==0 else (((12,13),) if pose==1 else ((19,13),)):
                        d.point(pt,fill="#251c28")
                sheet.paste(sprite,(step*32,pose*32))
        b=BytesIO()
        sheet.save(b,format="PNG")
        result[name]=b.getvalue()
    return result
