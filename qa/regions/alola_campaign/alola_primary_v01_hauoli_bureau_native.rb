# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_entry_native"
require_relative "alola_primary_v01_hauoli_story"

module AlolaPrimaryV01HauoliBureauProbe
  V=BlueAlolaV01HauoliStory
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  A=BlueAlolaFirstHauPrimary
  E=AlolaPrimaryV01HauoliEntryProbe
  DOOR=[6001,47,11].freeze
  PHOTO=[6001,50,15].freeze
  ENTRY=[6096,12,13].freeze
  HAU=[6096,13,11].freeze
  DESK=[6096,11,6].freeze
  MARK="ALOLA_PRIMARY_V01_HAUOLI_FINDER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAUOLI_FINDER_REOPEN_OK"

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-hauoli-bureau-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      AlolaHomeNative.step(d,[id,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Bureau source save outside QA")
    prior=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Bureau source save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    V.define_singleton_method(:say) { |line| lines << line }
    bag=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    dex=$player.pokedex
    captured=dex.owned?(:PIKACHU)
    initially_seen=dex.seen?(:PIKACHU)
    A.need(V.owner && C.visited? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6011.rxdata"),"Bureau proof requires proved city and no Route2")
    if phase=="hauoli_bureau_v01"
      A.need(V.state==[] && A.position==E::BEACH,"Bureau source must be the actual city arrival")
      consent=false
      V.define_singleton_method(:photo_prompt) { consent }
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        Y.action(2,4,E::BEACH,E::BEACH,4)
        A.need(V.state==["arrival"] && lines.size==1,"missing real city greeting")
        leg("approach")
        sealed=$PokemonGlobal.instance_variable_get(V::FIELD)
        $PokemonGlobal.instance_variable_set(V::FIELD,nil)
        Y.action(3,8,DOOR,DOOR,8)
        A.need(V.state==[],"Bureau created receipt without Lillie")
        $PokemonGlobal.instance_variable_set(V::FIELD,sealed)
        Y.action(3,8,DOOR,ENTRY,8)
        leg("hau")
        leg("staff")
        Y.action(3,8,DESK,DESK,8)
        A.need(V.outcome==:not_yet && V.state==["arrival"],"Finder was granted before speaking to Hau")
        leg("staff-hau")
        Y.action(2,6,HAU,HAU,6)
        A.need(V.state==%w[arrival hau_at_bureau] && lines.size==2,"Hau Bureau visit was not witnessed")
        leg("staff")
        Y.action(3,8,DESK,DESK,8)
        A.need(V.state==%w[arrival hau_at_bureau finder] && lines.size==3,"Finder setup missing")
        leg("back")
        Y.action(1,2,ENTRY,DOOR,2)
        leg("to-photo")
        Y.action(4,8,PHOTO,PHOTO,8)
        A.need(V.outcome==:declined && dex.seen?(:PIKACHU)==initially_seen,"Declining photo changed the Dex")
        consent=true
        Y.action(4,8,PHOTO,PHOTO,8)
        A.need(V.state==%w[arrival hau_at_bureau finder photo] && dex.seen?(:PIKACHU) &&
          dex.owned?(:PIKACHU)==captured && dex.equal?($player.pokedex) && lines.size==4,
          "Photo spot must use native seen registration, not capture or new Dex")
        Y.action(4,8,PHOTO,PHOTO,8)
        A.need(V.outcome==:already_seen && lines.size==4,"Photo receipt duplicated")
      end
      A.need(File.binread(slot)==prior && Dir.empty?(box) &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag && Game.save("File A",safe:true),
        "Bureau proof altered unrelated files/items")
      marker=MARK
    else
      A.need(phase=="hauoli_bureau_v01_cold" && A.position==PHOTO &&
        V.state==%w[arrival hau_at_bureau finder photo] && dex.seen?(:PIKACHU),
        "native Finder record vanished after cold reload")
      H.scene(box) { Y.action(4,8,PHOTO,PHOTO,8) }
      A.need(V.outcome==:already_seen && lines.empty? && File.binread(slot)==prior &&
        Dir.empty?(box) && BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag,
        "cold Finder proof changed state or re-granted the photo")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
