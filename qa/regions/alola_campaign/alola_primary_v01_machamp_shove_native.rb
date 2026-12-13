# frozen_string_literal: true
require_relative "alola_primary_v01_ancient_poni_path_native"
require_relative "alola_primary_v01_machamp_shove"
module AlolaPrimaryV01MachampShoveProbe
  T=BlueAlolaV01MachampShove
  P=AlolaPrimaryV01AncientPoniPathProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MACHAMP_PAGER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MACHAMP_PAGER_REOPEN_OK"
  def self.pager; ItemHandlers.triggerUseInField(T::T::PAGER); end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::P::Q::M::B::C::F.prepare_catalog!,"Machamp prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Machamp save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Machamp needs the authentic Hapu encounter")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T.zone? && !T.mounted?,"Machamp pager hooks unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T::P.singleton_class.prepend(P::Dialogue)
    inv=T::P::P::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="machamp_shove_v01"
      A.need(A.position==[6075,27,41] && !T.licensed? && T::P.coast_ready?,"Machamp license prefilled")
      H.scene(box) do
        A.need(pager!=1 && !T.mounted?,"Machamp mounted without its actual registration")
        P.walk(:from_south)
        A.need(P.press(:grandma)==:registered && P.press(:grandma)==:already_registered && T.licensed?,
          "grandmother did not register Machamp once")
        A.need(pager==1 && T.mounted? && $game_player.character_name==T::MOUNT && !$PokemonGlobal.bicycle,
          "native Ride Pager did not mount the right Pokémon")
        A.need(pager==1 && !T.mounted? && $game_player.character_name!=T::MOUNT,"Machamp did not dismount")
        P.walk(:south)
      end
      mark=MARK
    elsif phase=="machamp_shove_v01_cold"
      A.need(A.position==[6075,27,41] && T.licensed? && !T.mounted?,"Machamp license persisted with stale mount")
      H.scene(box) do
        A.need(pager==1 && T.mounted?,"Machamp no longer available after reopening")
        P.walk(:return)
        J::Y.action(1,4,[6075,2,31],[6074,49,41],4,timeout:160)
      end
      A.need(A.position==[6074,49,41] && T.licensed? && !T.mounted? && $game_player.character_name!=T::MOUNT,
        "Machamp mount leaked into the unlicensed route")
      mark=COLD
    else
      raise "unknown Machamp phase"
    end
    A.need(T::P::P::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Machamp changed the bag or older save")
    A.need(Game.save("File A",safe:true),"could not save Machamp license") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6075,4].join(","))
    puts mark
  end
end
