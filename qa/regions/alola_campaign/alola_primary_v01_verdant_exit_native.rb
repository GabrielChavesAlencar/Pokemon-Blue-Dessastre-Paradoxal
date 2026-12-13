# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_post_recon_native"
require_relative "alola_primary_v01_verdant_exit"

module AlolaPrimaryV01VerdantExitProbe
  J=AlolaPrimaryV01VerdantPostReconProbe
  E=BlueAlolaV01VerdantExit
  A=BlueAlolaFirstHauPrimary
  OFFER=BlueAlolaV01VerdantOffer
  MARK="ALOLA_PRIMARY_V01_VERDANT_ILIMA_RELEASE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_ILIMA_RELEASE_REOPEN_OK"

  module Dialogue
    def say(line)
      return super unless [BlueAlolaV01VerdantExit::LINE,BlueAlolaV01VerdantExit::REVISIT].include?(line)
      AlolaPrimaryV01VerdantExitProbe.lines << line
      AlolaPrimaryV01VerdantPostReconProbe.show_for_qa { super(line) }
    end
  end
  def self.lines; @lines; end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ilima save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid post-Recon predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(A.position==J::ROUTE && E.state && !File.exist?("Data/Map6012.rxdata"),"Ilima release needs the still-sealed Route 2 save")
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    AlolaIkiSeamSaveBoundary.install!
    Input.singleton_class.prepend(J::DialogueInput)
    OFFER.singleton_class.prepend(Dialogue)
    @lines=[]
    bag=BlueAlolaV01VerdantReward::INV.inventory
    roster=AlolaPrimaryV01Route2ReconProbe.roster_signature
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    action=proc { J::Y.action(OFFER::ID,8,J::ROUTE,J::ROUTE,8) }
    A.need(E.handle_offer==:unavailable,"calling Ilima outside the event shouldn't grant release")
    if phase=="verdant_ilima_exit_v01"
      A.need(!E.state["released"],"the predecessor already carries an Ilima release")
      J::H.scene(fence) do
        field=BlueAlolaV01VerdantPostRecon::FIELD
        recon=$PokemonGlobal.instance_variable_get(field)
        begin
          $PokemonGlobal.instance_variable_set(field,nil)
          action.call
          A.need(OFFER.outcome==:already_started && !E.state && lines.empty?,
            "Ilima granted release without the actual post-trial scene")
        ensure
          $PokemonGlobal.instance_variable_set(field,recon)
        end
        action.call
        A.need(OFFER.outcome==:released && E.state["released"] && lines==[E::LINE],"Ilima didn't grant release through the original NPC")
        action.call
        A.need(OFFER.outcome==:already_released && lines==[E::LINE,E::REVISIT],"Ilima repeated the release or the wrong dialog")
      end
      marker=MARK
    else
      A.need(phase=="verdant_ilima_exit_v01_cold" && E.state["released"],"Ilima permission was lost after reopening")
      original=E.state
      J::H.scene(fence) { action.call }
      A.need(OFFER.outcome==:already_released && E.state==original && lines==[E::REVISIT],"Ilima repeated the release after reopening")
      marker=COLD
    end
    A.need(A.position==J::ROUTE && BlueAlolaV01VerdantReward::INV.inventory==bag &&
      AlolaPrimaryV01Route2ReconProbe.roster_signature==roster && File.binread(slot)==bytes &&
      Dir.empty?(fence),"Ilima affected the party, bag, location or original save")
    A.need(Game.save("File A",safe:true),"failed to save Ilima release") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,27].join(","))
    puts marker
  end
end
