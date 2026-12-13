# frozen_string_literal: true
require_relative "alola_primary_v01_lush_forage_native"
require_relative "alola_primary_v01_lush_totem"

module AlolaPrimaryV01LushTotemProbe
  T=BlueAlolaV01LushTotem
  P=AlolaPrimaryV01LushForageProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MALLOW_LURANTIS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MALLOW_LURANTIS_REOPEN_OK"
  class << self
    attr_accessor :started,:allies
  end
  module Scene
    def create_battle_scene
      e=super
      if T::W.active?
        e.extend(H::SceneInput)
        e.extend(Metrics)
      end
      e
    end
  end
  module Metrics
    def pbStartBattle(b)
      q=AlolaPrimaryV01LushTotemProbe
      p=b.pbParty(1).first
      q.started<<[T::W.tag,p.species,p.level,p.item_id]
      if T::W.tag==:totem
        A.need(b.totemBattle==[:SPEED,2] && b.sosBattle && p.gender==1,"Lurantis Totem rule missing")
      end
      super
    end
    def pbSOSJoin(i)
      foe=@battle.battlers[i]
      AlolaPrimaryV01LushTotemProbe.allies<<foe.species
      super
    end
  end

  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-lush-totem-#{tag}.csv",chomp:true).each do |row|
      dir,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[6048,x,y])
    end
  end
  def self.kukui
    at=[6048,17,49]
    J::Y.action(16,6,at,at,6,timeout:120)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    stock=GameData::Item.get(:TM67).move
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T.prepare_catalog!,"Lush regional catalog incomplete")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Lurantis proof outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Lurantis needs authentic cooked ingredients")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    AlolaPrimaryV01LushCorridorProbe::T.singleton_class.prepend(AlolaPrimaryV01LushCorridorProbe::Dialogue)
    T::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.started=[]
    self.allies=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    A.need(T.queue==[:mago_fomantis,:totem],"wanted only the authentic wrong berry and Totem")
    if phase=="lush_totem_v01"
      A.need(A.position==[6048,16,49] && T.state==[] && !T.lab_requested?,"fight started at wrong checkpoint")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk("kukui")
        A.need(kukui==:blocked,"Kukui granted his event before the Totem")
        walk("mallow")
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(P::P.press(:mallow)==:retry && T.state==[],"loss erased or advanced recipe")
        strong=Pokemon.new(:TALONFLAME,73)
        strong.moves=[Pokemon::Move.new(:FLAMETHROWER)]
        strong.heal
        H.move=:FLAMETHROWER
        $player.party.replace([strong])
        A.need(P::P.press(:mallow)==:won && T.state==[:mago_fomantis],"wrong Berry ambush was not completed")
        strong.heal
        A.need(P::P.press(:mallow)==:won && T.state==T.queue,"Totem Lurantis did not complete")
        $player.party.replace(Marshal.load(party))
        A.need(P::P.press(:mallow)==:awarded && P::P.press(:mallow)==:already_awarded,
          "Grassium/Nest Balls missing or duplicated")
        walk("kukui")
        A.need(kukui==:given && kukui==:already_given && T.lab_requested?,"Smart Strike visit receipt failed")
      end
      expected=bag.merge(T::BALL=>bag.fetch(T::BALL,0)+10,T::TM=>1,
          T::CRYSTAL=>[bag.fetch(T::CRYSTAL,0),1].max)
      A.need(T::INV.inventory==expected && started==[
        [:mago_fomantis,:FOMANTIS,17,nil],[:mago_fomantis,:FOMANTIS,17,nil],[:totem,:LURANTIS,24,:POWERHERB]] &&
        allies.first==:KECLEON && (allies-[:KECLEON,:COMFEY]).empty?,"native Lurantis roster, ally or prizes not proved")
      marker=MARK
    elsif phase=="lush_totem_v01_cold"
      A.need(A.position==[6048,17,49] && T.lab_requested?,"Kukui or Mallow record lost after reopening")
      H.scene(box) do
        A.need(kukui==:already_given,"Kukui repeated gift after reopening")
        walk("mallow")
        A.need(P::P.press(:mallow)==:already_awarded,"Mallow repeated reward after reopening")
        walk("kukui")
      end
      A.need(started.empty? && T::INV.inventory==bag,"cold opening reset fights or satchel")
      marker=COLD
    else
      raise "unknown Lurantis proof"
    end
    A.need(A.position==[6048,17,49] && T.lab_requested? && GameData::Item.get(:TM67).move==stock &&
      File.binread(slot)==old && Dir.empty?(box),"Lurantis changed saves or stock Smart Strike mapping")
    A.need(Game.save("File A",safe:true),"could not save Mallow and Kukui result") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6048,16].join(","))
    puts marker
  end
end
