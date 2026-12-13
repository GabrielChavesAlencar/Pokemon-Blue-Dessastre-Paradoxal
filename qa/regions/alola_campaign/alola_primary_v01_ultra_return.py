"""Preserve the approved plazas while adding the story return's action route."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import dry,layout,need
from alola_route01_primary_starter import path
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

def mount(altar,city,tiles):
    a,c=loads(altar),loads(city)
    ga,gc=layout(a),layout(c)
    ae,ce=a.attrs["@events"],c.attrs["@events"]
    need(ga[:2]==gc[:2]==(52,43) and set(ae)==set(range(1,9)) and set(ce)=={1,2,3},
         "Ultra return requires registered plaza and altar actors")
    original=len(ae[2].attrs["@pages"])
    ae[2].attrs["@pages"].append(page(ae[2],"","A"))
    def floor(m):
        return dry(m,tiles)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    paths={"down_city":path((26,11),(26,32),floor(c)),
           "to_companion":path((26,32),(25,32),floor(c)),
           "to_lusamine":path((30,11),(24,10),floor(a)),
           "to_canyon":path((24,10),(26,40),floor(a))}
    blob=serialize(a,extra_classes=CLASSES)
    need(loads(blob)==a and layout(a)==ga and len(ae[2].attrs["@pages"])==original+1,
         "Ultra return cannot reshape the altar")
    return blob,paths
