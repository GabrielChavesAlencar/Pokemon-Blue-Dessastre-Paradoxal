# frozen_string_literal: true
require_relative "alola_primary_v01_kukui_z_demo_native"
require_relative "alola_primary_v01_route3_seam"

module AlolaPrimaryV01Route3SeamProbe
  T=BlueAlolaV01Route3Seam
  D=BlueAlolaV01KukuiZDemo
  J=AlolaPrimaryV01VerdantPostReconProbe
  A=BlueAlolaFirstHauPrimary
  N=AlolaHomeNative
  R2=[T::R2,*T::R2_STAND].freeze
  R3=[T::R3,*T::R3_STAND].freeze
  MARK="ALOLA_PRIMARY_V01_ROUTE3_WEST_SEAM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE3_WEST_SEAM_REOPEN_OK"

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-route3-seam-#{tag}.csv",chomp:true).each do |line|
      dir,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end

  def self.enter
    J::Y.action(29,6,R2,R3,6,timeout:80)
    A.need($game_map.events.keys==[1] && [$game_map.width,$game_map.height]==[43,44],
      "Rota 3 entered a pilot or opened a different sector")
  end

  def self.leave
    J::Y.action(1,4,R3,R2,4,timeout:80)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 3 save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Kukui predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(D.state && D.state["shown"] && T.verified_map? &&
      !T.can_enter? && !T.can_return?,"wrong approved Route 3 mount or invalid direct teleport")
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    bag=BlueAlolaV01VerdantReward::INV.inventory
    roster=AlolaPrimaryV01Route2ReconProbe.roster_signature
    story=D.state
    recon=BlueAlolaV01VerdantPostRecon.state
    case phase
    when "route3_seam_v01"
      A.need(A.position==D::AT,"wrong Kukui demo end point")
      J::H.scene(fence) do
        walk("to-cave")
        J::Y.action(25,2,J::ROUTE,J::STAND,8,timeout:80)
        J.exit_gallery(J::ROUTE,8)
        A.need(BlueAlolaV01VerdantPostRecon.state==recon,"new map broke Verdant access/history")
        walk("from-cave")
        walk("from-kukui")
        receipt=$PokemonGlobal.instance_variable_get(D::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(D::FIELD,nil)
          J::Y.action(29,6,R2,R2,6)
          A.need(A.position==R2 && !D.state["shown"],"Route 3 opened before Kukui")
        ensure
          $PokemonGlobal.instance_variable_set(D::FIELD,receipt)
        end
        # Transparent Action events may legally be stood on in the pinned engine.
        # Walking over one must not transfer, and there is no implied connection beyond it.
        if $game_player.passable?(*T::R2_STAND,6)
          N.step(6,[T::R2,*T::R2_EDGE])
          A.need(!$game_player.passable?(*T::R2_EDGE,6),"unregistered exit beyond Route 2")
          N.step(4,R2)
        end
        enter
        walk("east")
        walk("west")
        leave
        enter
      end
      marker=MARK
    when "route3_seam_v01_cold"
      A.need(A.position==R3,"Route 3 save reopened in the wrong map")
      J::H.scene(fence) do
        leave
        walk("to-kukui")
        walk("from-kukui")
        enter
      end
      marker=COLD
    else
      raise "unknown Phase"
    end
    A.need(A.position==R3 && D.state==story && BlueAlolaV01VerdantPostRecon.state==recon &&
      BlueAlolaV01VerdantReward::INV.inventory==bag && AlolaPrimaryV01Route2ReconProbe.roster_signature==roster &&
      File.binread(slot)==bytes && Dir.empty?(fence),"Route 3 seam changed a save, story receipt, team or bag")
    A.need(Game.save("File A",safe:true),"could not save Route 3 arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6012,2].join(","))
    puts marker
  end
end
