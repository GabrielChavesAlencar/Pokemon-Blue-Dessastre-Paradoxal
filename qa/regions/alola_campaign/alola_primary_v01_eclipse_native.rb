# frozen_string_literal: true
require_relative "alola_primary_v01_lab_native"
require_relative "alola_primary_v01_eclipse"

module AlolaPrimaryV01EclipseProbe
  T=AlolaPrimaryV01LabProbe
  E=BlueAlolaV01Eclipse
  L=T::L
  A=T::A
  H=T::H
  S=T::S
  MARK="ALOLA_PRIMARY_V01_ECLIPSE_AFTER_ROTOM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ECLIPSE_REOPEN_OK"

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"bad eclipse fixture path")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid eclipse fixture save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    cues=[]
    E.define_singleton_method(:announce) { |line| cues << [line,E.tone_key($game_screen.tone)] }
    if phase=="eclipse_v01"
      A.need(A.position==L::KUKUI && L.upgraded? && !E.witnessed?,"eclipse fixture needs actual Rotom upgrade")
      S.scene(fence) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        tone=E.tone_key($game_screen.tone)
        bag=H::REWARD.inventory
        dex=$player.pokedex
        E.after_exit
        A.need(cues.empty? && !E.witnessed?,"eclipse ran without leaving the lab")
        rotom=$PokemonGlobal.instance_variable_get(L::P::FIELD)
        $PokemonGlobal.instance_variable_set(L::P::FIELD,nil)
        T.leg("to-exit")
        T.action(1,2,E::MAP_EXIT,L::OUT,face:2)
        A.need(cues.empty? && !E.witnessed? && E.tone_key($game_screen.tone)==tone,
          "eclipse ran before Rotom")
        T.action(6,8,L::OUT,L::INSIDE,face:8)
        $PokemonGlobal.instance_variable_set(L::P::FIELD,rotom)
        T.leg("from-entry-to-exit")
        before=$player.party.map(&:object_id)
        T.action(1,2,E::MAP_EXIT,L::OUT,face:2)
        A.need(E.last_result==:witnessed && E.witnessed? && cues.map(&:first)==E::LINES &&
          cues.all? { |_,dark| dark.first(3).zip(tone.first(3)).all? { |x,y| x<y } } &&
          E.tone_key($game_screen.tone)==tone && $player.pokedex.equal?(dex) &&
          H::REWARD.inventory==bag && $player.party.map(&:object_id)==before,
          "eclipse effect or story order failed")
      end
      A.need(Dir.empty?(fence) && File.binread(slot)==bytes && Game.save("File A",safe:true),
        "eclipse save altered outside fixture")
      marker=MARK
    else
      A.need(phase=="eclipse_v01_cold" && A.position==L::OUT && E.witnessed?,"eclipse did not persist")
      S.scene(fence) do
        tone=E.tone_key($game_screen.tone)
        T.action(6,8,L::OUT,L::INSIDE,face:8)
        T.leg("from-entry-to-exit")
        T.action(1,2,E::MAP_EXIT,L::OUT,face:2)
        A.need(E.last_result==:already_seen && cues.empty? && E.tone_key($game_screen.tone)==tone,
          "return to lab replayed the eclipse")
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(fence),"eclipse cold test changed save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6010,1].join(","))
    puts marker
  end
end
