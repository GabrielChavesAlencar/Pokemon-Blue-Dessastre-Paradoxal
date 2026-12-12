# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_bureau_native"
require_relative "alola_primary_v01_hauoli_commercial"

module AlolaPrimaryV01HauoliCommercialProbe
  Q=BlueAlolaV01HauoliCommercial
  V=BlueAlolaV01HauoliStory
  B=AlolaPrimaryV01HauoliBureauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  A=BlueAlolaFirstHauPrimary
  N=AlolaHomeNative
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  T=[6001,40,13].freeze
  I=[6001,17,13].freeze
  F=[6001,18,13].freeze
  M=[6001,29,23].freeze
  MARK="ALOLA_PRIMARY_V01_HAUOLI_COMMERCIAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAUOLI_COMMERCIAL_REOPEN_OK"

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-hauoli-commercial-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.action(id,p)
    Y.action(id,8,p,p,8)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"commercial save outside QA")
    before=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"commercial save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    Q.define_singleton_method(:say) { |v| lines << v }
    bag=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    A.need(V.state&.include?("finder") && C.visited? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6011.rxdata"),"commercial proof missing Finder or Route2 fence")
    if phase=="hauoli_commercial_v01"
      A.need(A.position==B::PHOTO && Q.state.fetch("cues").empty? && Q.state.fetch("stickers").empty?,
        "commercial start must follow authentic Finder profile")
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        leg("photo-boutique")
        old=$PokemonGlobal.instance_variable_get(V::FIELD)
        $PokemonGlobal.instance_variable_set(V::FIELD,nil)
        action(5,T)
        A.need(Q.outcome==:unavailable && lines.empty?,"boutique accepted missing Finder")
        $PokemonGlobal.instance_variable_set(V::FIELD,old)
        action(5,T)
        A.need(Q.outcome==:recorded && Q.state.fetch("cues")==["boutique"],"boutique cue missing")
        leg("boutique-center")
        leg("center-sticker")
        action(7,F)
        A.need(Q.outcome==:not_yet && !$game_self_switches[[6001,7,"A"]],"sticker collectible opened before Ilima")
        N.step(4,I)
        action(6,I)
        A.need(Q.state.fetch("cues")==%w[boutique stickers] && lines.size==2,"Ilima did not introduce stickers")
        N.step(6,F)
        action(7,F)
        A.need(Q.state.fetch("stickers")==["hauoli_center_east"] && $game_self_switches[[6001,7,"A"]],
          "first sticker was not registered")
        $game_player.turn_generic(8)
        A.need(!$game_player.check_event_trigger_there([0]),"sticker can be collected twice")
        leg("sticker-malasada")
        action(8,M)
        A.need(Q.state.fetch("cues")==Q::FLOW && Q.state.fetch("stickers").size==1 && lines.size==4,
          "Malasada dialogue, count or order invalid")
      end
      A.need(File.binread(slot)==before && Dir.empty?(box) &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag && Game.save("File A",safe:true),
        "commercial proof changed unrelated saves or inventory")
      marker=MARK
    else
      A.need(phase=="hauoli_commercial_v01_cold" && A.position==M &&
        Q.state.fetch("cues")==Q::FLOW && Q.state.fetch("stickers")==["hauoli_center_east"] &&
        $game_self_switches[[6001,7,"A"]],"commercial notices or sticker did not reopen")
      H.scene(box) { action(8,M) }
      A.need(Q.outcome==:already_recorded && File.binread(slot)==before && Dir.empty?(box) && lines.empty? &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag,"Malasada scene or sticker repeated")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
