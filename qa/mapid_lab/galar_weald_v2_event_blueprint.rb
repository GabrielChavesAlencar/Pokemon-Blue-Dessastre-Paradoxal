# frozen_string_literal: true
# Makes a proposed native event overlay in memory only. It does not load or
# save a game, touch binaries, allocate region IDs, or configure live hooks.
require "digest"
require "pathname"

module BlueGalarWealdEventBlueprint
  extend self
  C=BlueGalarWealdChapter
  ART={
    "Graphics/Characters/NPC_SWSH_Leon.png"=>"28c1a7c27da23f9b7ce4a81905e68ec5b6f83401",
    "Graphics/Characters/NPC_SWSH_Mom.png"=>"c29e4c6823cf412416dbf2c3fa94281bdf575040",
    "Graphics/Characters/Followers/WOOLOO.png"=>"a84305320f8b42240387b7cb2b1a2a10d86ea58f",
    "Audio/SE/Cries/WOOLOO.ogg"=>"5f48e70dcbe943877eb3f9fd41f50ac975b17e21"
  }.freeze

  def verify_cast(root)
    base=Pathname.new(root).realpath
    ART.all? do |rel,sha|
      p=base.join(rel)
      next false unless p.file? && !p.symlink? && p.realpath.to_s.start_with?(base.to_s+File::SEPARATOR)
      next false unless p.size.between?(12,500_000)
      data=p.binread
      next false unless Digest::SHA1.hexdigest("blob #{data.bytesize}\0"+data)==sha
      rel.end_with?(".png") ? data.byteslice(0,8)=="\x89PNG\r\n\x1a\n".b &&
        data.byteslice(16,8).unpack("N2")==[256,256] : data.start_with?("OggS")
    end
  end

  def build(maps, donor_root:, verify_map:, passable_role:)
    raise ArgumentError,"unverified cast" unless verify_cast(donor_root)
    overlay(maps,verify_map:verify_map,passable_role:passable_role)
  end

  # Separate from build so the unit fixture can validate shape without shipping
  # donor data. No runtime attachment is performed even if this succeeds.
  def overlay(maps,verify_map:,passable_role:)
    check(maps.is_a?(Hash) && maps.keys.sort==C::SIZE.keys.sort && verify_map.is_a?(Proc) &&
      passable_role.is_a?(Proc),"wrong isolated map cohort")
    maps.each do |id,raw|
      check(raw.is_a?(RPG::Map) && [raw.width,raw.height]==C::SIZE.fetch(id) &&
            verify_map.call(id,raw,C::REVISION)==true,"exact input map attestation failed")
    end
    C::CONTACT.each do |key,row|
      mid,id,_,xy,stand,trigger,_,_=row
      raw=maps[mid]
      check(passable_role.call(mid,*stand)==:dry,"blocked approach for #{key}")
      if [:chase,:exit].include?(key)
        check(passable_role.call(mid,*xy)==:sealed,"cap would create a cardinal opening")
        check(raw.events[id].nil? || prior_door?(key,raw.events[id]),"unowned existing door.")
      else
        check(passable_role.call(mid,*xy)==:dry && !raw.events.key?(id),"contact overlaps a wall or unrelated event")
      end
      check(trigger==0 || xy==stand,"touch is not on its standing cell")
      check(raw.events.values.none?{|e| e.id!=id && [e.x,e.y]==xy},"contact cell occupied")
    end
    C::CAST.each do |id,(mid,_,xy,_)|
      raw=maps[mid]
      check(!raw.events.key?(id) && raw.events.values.none?{|e|[e.x,e.y]==xy} &&
        passable_role.call(mid,*xy)==:dry,"unowned or blocked cast slot")
    end
    check((1..3).all?{|x|passable_role.call(7000,x,29)==:dry} &&
      passable_role.call(7000,0,29)==:sealed,"Wooloo route would change the boundary")
    # No derived event changes original graphics, tile data, encounter lists or
    # global connections. Copy only after complete validation.
    staged=Marshal.load(Marshal.dump(maps))
    C::CONTACT.each do |key,(mid,id,name,xy,_,trigger,face,graphic)|
      e=RPG::Event.new(*xy)
      e.id=id
      e.name=name
      p=e.pages.first
      kind={chase: :in,exit: :out,rescue: :rescue}[key]
      if kind
        apply_page(p,trigger,graphic,face ? 10-face : 2,false,transfer(kind))
      elsif key==:mom
        apply_page(p,trigger,graphic,2,false,script('status=BlueGalarWealdChapter.mother!(self); '          'pbMessage(_INTL("Mãe: Leve estas cinco Poké Bolas na viagem.")) if status==:granted; '          'pbMessage(_INTL("Sua mochila está cheia. Volte quando tiver espaço.")) if status==:bag_refused'))
      else
        apply_page(p,1,"",2,true,script("BlueGalarWealdChapter.beat!(self, :#{key})"))
      end
      if key==:rescue
        visible=Marshal.load(Marshal.dump(p))
        condition(visible,"A")
        apply_page(p,0,"",2,true,empty_list)
        e.pages << visible
        e.pages << hidden("B")
      end
      staged[mid].events[id]=e
    end
    C::CAST.each do |id,(mid,name,xy,graphic)|
      e=RPG::Event.new(*xy)
      e.id=id
      e.name=name
      p=e.pages.first
      if id==7210
        apply_page(p,0,graphic,4,true,empty_list)
        e.pages << hidden("A")
      else
        show=RPG::Event::Page.new
        condition(show,"A")
        apply_page(show,0,graphic,2,true,empty_list)
        apply_page(p,0,"",2,true,empty_list)
        e.pages << show
        e.pages << hidden("B")
      end
      staged[mid].events[id]=e
    end
    staged
  end

  private

  def check(val,msg); raise ArgumentError,msg unless val; end
  def script(text); [RPG::EventCommand.new(355,0,[text]),RPG::EventCommand.new(0,0,[])]; end
  def empty_list; [RPG::EventCommand.new(0,0,[])]; end
  def condition(page,key)
    page.condition.self_switch_valid=true
    page.condition.self_switch_ch=key
  end
  def hidden(key)
    p=RPG::Event::Page.new
    condition(p,key)
    apply_page(p,0,"",2,true,empty_list)
    p
  end
  def apply_page(page,trigger,graphic,facing,through,list)
    page.trigger=trigger
    page.through=through
    page.graphic.character_name=graphic
    page.graphic.direction=facing
    page.list=list
  end
  def transfer(kind)
    [RPG::EventCommand.new(111,0,[12,"BlueGalarWealdChapter.arm!(self, :#{kind})"]),
     RPG::EventCommand.new(201,1,C::DEST.fetch(kind).dup),
     RPG::EventCommand.new(355,1,["BlueGalarWealdChapter.finish!(self, :#{kind})"]),
     RPG::EventCommand.new(0,1,[]),RPG::EventCommand.new(412,0,[]),RPG::EventCommand.new(0,0,[])]
  end
  def prior_door?(key,e)
    _,id,name,xy,_,_,_,_=C::CONTACT.fetch(key)
    kind={chase: :in,exit: :out}.fetch(key)
    return false unless e.id==id && e.name==name && [e.x,e.y]==xy && e.pages.length==1
    p=e.pages.first
    side={chase: :postwick,exit: :weald}.fetch(key)
    p.trigger==0 && p.through==false && p.graphic.character_name=="" &&
      p.list.map(&:code)==[111,201,0,412,0] &&
      p.list[0].parameters==[12,"BlueGalarWealdDoor.allowed?(self, :#{side})"] &&
      p.list[1].parameters==C::DEST.fetch(kind)
  end
end
