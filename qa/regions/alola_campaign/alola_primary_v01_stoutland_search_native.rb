# frozen_string_literal: true
require_relative "alola_primary_v01_paniola_story_native"
require_relative "alola_primary_v01_stoutland_search"

module AlolaPrimaryV01StoutlandSearchProbe
  S=BlueAlolaV01StoutlandSearch
  P=AlolaPrimaryV01PaniolaProbe
  J=P::J
  A=P::A
  N=P::N
  H=P::H
  MARK="ALOLA_PRIMARY_V01_STOUTLAND_RANCH_SEARCH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_STOUTLAND_RANCH_SEARCH_REOPEN_OK"
  class << self
    attr_accessor :sniff
  end
  module Button
    def press?(key)
      return true if key==Input::BACK && AlolaPrimaryV01StoutlandSearchProbe.sniff
      super
    end
  end
  module Chat
    def say(line)
      AlolaPrimaryV01StoutlandSearchProbe::J.show_for_qa { super(line) }
    end
  end
  def self.walk(id)
    File.readlines("Data/alola-primary-v01-stoutland-#{id}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6043,x,y])
    end
  end
  def self.pick(id)
    _,_,spot,face=S::ROWS.fetch(id)
    at=[6043,*spot]
    J::Y.action(id,face,at,at,face,timeout:85)
    S.outcome
  end
  def self.pager
    ItemHandlers.triggerUseInField(S::K::PAGER)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(S::K.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Stoutland save outside QA")
    old=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Stoutland registration save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(S.install! && S.eligible? && !S.mounted?,"Stoutland was not scoped to the Rancho")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Input.singleton_class.prepend(Button)
    S.singleton_class.prepend(Chat)
    self.sniff=false
    bag=S::K::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="stoutland_search_v01"
      A.need(A.position==[6043,19,16],"wrong starting paddock")
      H.scene(box) do
        A.need(pager==1 && S.mounted? && !$PokemonGlobal.bicycle,"Ride Pager did not mount Stoutland")
        walk(3)
        A.need(pick(3)==:unavailable && S.live_item(3),"buttonless search consumed an item")
        self.sniff=true
        A.need(S.cue==:close && pick(3)==:picked,"Stoutland did not detect or retrieve Repel")
        walk(4)
        A.need(S.cue==:close && pick(4)==:picked,"Stoutland did not retrieve Moomoo Milk")
        walk(5)
        A.need(S.cue==:close && pick(5)==:picked,"Stoutland did not retrieve Fresh Water")
        self.sniff=false
        A.need(pager==1 && !S.mounted?,"Stoutland did not dismount")
      end
      wanted=bag.merge(REPEL:bag.fetch(:REPEL,0)+1,MOOMOOMILK:bag.fetch(:MOOMOOMILK,0)+1,
        FRESHWATER:bag.fetch(:FRESHWATER,0)+1)
      A.need(S::K::INV.inventory==wanted,"Stoutland rewards were not single native additions")
      marker=MARK
    elsif phase=="stoutland_search_v01_cold"
      H.scene(box) do
        A.need(pager==1 && S.mounted?,"Stoutland could not mount after reopen")
        self.sniff=true
        A.need(S.cue.nil? && S::ROWS.keys.all? { |id| !S.live_item(id) && $game_self_switches[[6043,id,"A"]]==true },
          "a collected hidden item returned after reopening")
        self.sniff=false
        A.need(pager==1 && S::K::INV.inventory==bag,"Stoutland changed the prior bag")
      end
      marker=COLD
    else
      raise "unknown Stoutland phase"
    end
    A.need(A.position==[6043,7,14] && File.binread(slot)==old && Dir.empty?(box) &&
      !S.mounted? && !$PokemonGlobal.bicycle,"Stoutland wrote the predecessor or leaked mount state")
    A.need(Game.save("File A",safe:true),"could not save Ranch collection state") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6043,3].join(","))
    puts marker
  end
end
