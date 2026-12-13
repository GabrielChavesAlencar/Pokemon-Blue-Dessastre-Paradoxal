# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_exit_native"
require_relative "alola_primary_v01_kukui_z_demo"

module AlolaPrimaryV01KukuiZProbe
  D=BlueAlolaV01KukuiZDemo
  E=BlueAlolaV01VerdantExit
  A=BlueAlolaFirstHauPrimary
  J=AlolaPrimaryV01VerdantPostReconProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_KUKUI_Z_MOVE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_KUKUI_Z_MOVE_REOPEN_OK"

  module Narration
    def tell(line)
      AlolaPrimaryV01VerdantPostReconProbe.show_for_qa { super(line) }
    end
  end
  module Hit
    def zmove(battle,user,args)
      super
      puts "ALOLA_PRIMARY_V01_KUKUI_NATIVE_BREAKNECK_BLITZ #{user.level} #{args.join(",")}"
      AlolaPrimaryV01KukuiZProbe.hit
    end
  end
  def self.hit; @hits+=1; end

  # Essentials advances this one ordinary clock when reading play_time.
  # All other statistics still need byte-identical values after the action.
  def self.stat_payload(stats)
    stats.instance_variables.reject { |field| field==:@play_time }.to_h do |field|
      [field,Marshal.dump(stats.instance_variable_get(field))]
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Kukui save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Ilima predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    D.singleton_class.prepend(Narration)
    D.singleton_class.prepend(Hit)
    @hits=0
     fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    A.need(D.state && !File.exist?("Data/Map6012.rxdata"),
      "Kukui must start authentically before Route 3 is mounted")

    # Walking to Kukui is an ordinary step and may increment the global
    # step counter. Compare campaign state around each rendered interaction.
    actor=proc do
      bag=$bag
      party=$player.party.dup
      party_signature=AlolaPrimaryV01Route2ReconProbe.roster_signature
      dex=$player.pokedex
      statistics=$stats
      cash=$player.money
      snapshots=[bag,dex].map { |x| Marshal.dump(x) }
      progress=stat_payload(statistics)
      old_play_time=statistics.play_time
      started=System.uptime
      J::Y.action(D::ID,8,D::AT,D::AT,8,timeout:90)
      A.need($bag.equal?(bag) && Marshal.dump($bag)==snapshots[0],"Kukui changed the player's bag")
      A.need($player.party==party && AlolaPrimaryV01Route2ReconProbe.roster_signature==party_signature,
        "Kukui changed the player's party")
      A.need($player.pokedex.equal?(dex) && Marshal.dump($player.pokedex)==snapshots[1],
        "Kukui changed the player's Pokédex")
      step_play_time=$stats.play_time
      observed=stat_payload($stats)
      changed=(progress.keys|observed.keys).select { |field| progress[field]!=observed[field] }
      A.need($stats.equal?(statistics) && changed.empty?,
        "Kukui changed campaign statistics during the interaction: #{changed.inspect}")
      elapsed=System.uptime-started
      A.need(step_play_time>=old_play_time && step_play_time-old_play_time<=elapsed+0.35,
        "Kukui advanced the ordinary play clock outside elapsed time")
      puts "ALOLA_PRIMARY_V01_KUKUI_NONCLOCK_STATS_UNCHANGED"
      A.need($player.money==cash,"Kukui changed the player's money")
    end
    if phase=="kukui_z_demo_v01"
      A.need(A.position==J::ROUTE && !D.state["shown"] && D.play==:unavailable,
        "Kukui demo accepts only the first physical interaction")
      J::H.scene(fence) do
        N.step(6,D::AT)
        release=$PokemonGlobal.instance_variable_get(E::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(E::FIELD,nil)
          actor.call
          A.need(D.outcome==:unavailable && @hits.zero? && !D.state,"Kukui taught Z-Moves before Ilima")
        ensure
          $PokemonGlobal.instance_variable_set(E::FIELD,release)
        end
        actor.call
        A.need(D.outcome==:shown && D.state["shown"] && @hits==1,"Kukui did not show exactly one native Z-Move")
        actor.call
        A.need(D.outcome==:already_shown && @hits==1,"Kukui repeated the battle")
      end
      marker=MARK
    else
      A.need(phase=="kukui_z_demo_v01_cold" && A.position==D::AT && D.state["shown"],
        "Kukui tutorial receipt lost on reopening")
      J::H.scene(fence) { actor.call }
      A.need(D.outcome==:already_shown && @hits.zero?,"Kukui launched a second demo after reopening")
      marker=COLD
    end
    A.need(A.position==D::AT && File.binread(slot)==bytes && Dir.empty?(fence),
      "Kukui changed the player's location or previous save")
    A.need(Game.save("File A",safe:true),"could not save the Kukui Z-Move receipt") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,28].join(","))
    puts marker
  end
end
