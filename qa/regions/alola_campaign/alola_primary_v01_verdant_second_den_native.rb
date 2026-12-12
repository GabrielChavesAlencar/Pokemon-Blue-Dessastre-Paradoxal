# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_first_den_native"
require_relative "alola_primary_v01_verdant_second_den"

module AlolaPrimaryV01VerdantSecondDenProbe
  D=BlueAlolaV01VerdantSecondDen
  P=BlueAlolaV01VerdantFirstDen
  O=BlueAlolaV01VerdantOffer
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  T=AlolaPrimaryV01HauoliBattlesProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  SOUTH=[6032,23,7].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_SECOND_DEN_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_SECOND_DEN_REOPEN_OK"

  module Input
    def create_battle_scene
      scene=super
      scene.extend(H::SceneInput) if D.active?
      scene
    end
  end

  def self.step_battle(result)
    A.need(A.position==SOUTH && N.idle? && !$game_player.through &&
      $game_player.passable?(23,7,8),"second den physical approach is blocked")
    deadline=System.uptime+110
    $game_player.move_generic(8,true)
    stable=0
    while stable<3
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<deadline,
        "second den approach never returned: #{A.position.inspect}, outcome=#{D.outcome.inspect}")
      stable=(A.position==D::AT && N.idle? && D.outcome==result) ? stable+1 : 0
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"second den fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"second den predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(D.state && O.verified_gallery? && !File.exist?("Data/Map6012.rxdata") &&
      $game_map.events.keys.sort==[1,P::ID,D::ID],"second den requires first victory and sealed other areas")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    first=P.state
    items=INV.inventory
    D.install!
    BattleCreationHelperMethods.singleton_class.prepend(Input)
    H.commands=0
    if phase=="verdant_second_den_v01"
      A.need(A.position==P::AT && !D.state["won"],"second den must start from the real first-den save")
      H.scene(fence) do
        File.readlines("Data/alola-primary-v01-verdant-second-den.csv",chomp:true).each do |row|
          d,x,y=row.split(",").map { |v| Integer(v) }
          N.step(d,[6032,x,y])
        end
        receipt=$PokemonGlobal.instance_variable_get(P::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(P::FIELD,nil)
          N.step(8,D::AT)
          A.need(!D.state && H.commands==0,"second den bypassed first victory")
        ensure
          $PokemonGlobal.instance_variable_set(P::FIELD,receipt)
        end
        $game_player.turn_generic(8)
        A.need(D.play(Object.new)==:unavailable && H.commands==0,"second den allowed turning or a direct call")
        N.step(2,SOUTH)
        original=Marshal.dump($player.party)
        mon=$player.party.first
        $player.party.replace([mon])
        T.prep(mon,:GROWL,true)
        step_battle(:retry)
        A.need(!D.state["won"] && H.commands>0,"loss did not exercise the native battle or advanced the stage")
        N.step(2,SOUTH)
        commands=H.commands
        T.prep(mon,:AURASPHERE)
        mon.level=24
        mon.calc_stats
        mon.heal
        step_battle(:won)
        A.need(D.state["won"] && H.commands>commands,"second den did not witness a victory")
        commands=H.commands
        N.step(2,SOUTH)
        N.step(8,D::AT)
        A.need(H.commands==commands,"second den repeated after winning")
        $player.party.replace(Marshal.load(original))
      end
      A.need(P.state==first && INV.inventory==items && File.binread(slot)==bytes && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"second den changed the first win, inventory or save boundary")
      marker=MARK
    else
      A.need(phase=="verdant_second_den_v01_cold" && A.position==D::AT && D.state["won"],"second win lost on reopen")
      H.scene(fence) do
        N.step(2,SOUTH)
        N.step(8,D::AT)
      end
      A.need(P.state==first && D.state["won"] && H.commands.zero? && INV.inventory==items &&
        File.binread(slot)==bytes && Dir.empty?(fence),"second den repeated or wrote on reopen")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
