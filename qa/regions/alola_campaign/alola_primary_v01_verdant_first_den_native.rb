# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_offer_native"
require_relative "alola_primary_v01_hauoli_battles_native"
require_relative "alola_primary_v01_verdant_first_den"

module AlolaPrimaryV01VerdantFirstDenProbe
  D=BlueAlolaV01VerdantFirstDen
  G=AlolaPrimaryV01VerdantGalleryProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  N=AlolaHomeNative
  T=AlolaPrimaryV01HauoliBattlesProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  MARK="ALOLA_PRIMARY_V01_VERDANT_FIRST_DEN_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_FIRST_DEN_REOPEN_OK"
  module Input
    def create_battle_scene
      scene=super
      scene.extend(H::SceneInput) if D.active?
      scene
    end
  end

  def self.act(want)
    Y.action(D::ID,8,D::AT,D::AT,8,timeout:110)
    A.need(D.outcome==want,"first den expected #{want}, got #{D.outcome.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"first den fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"first den predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    o=BlueAlolaV01VerdantOffer
    A.need(D.state && o.verified_gallery? && !File.exist?("Data/Map6012.rxdata") &&
      $game_map.events.keys.sort==[1,D::ID],"first den requires authentic Ilima consent with other areas shut")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    o.define_singleton_method(:say) { |_| nil }
    inv=INV.inventory
    D.install!
    BattleCreationHelperMethods.singleton_class.prepend(Input)
    H.commands=0
    if phase=="verdant_first_den_v01"
      A.need(A.position==G::C && !D.state["won"],"first den starts from Ilima's genuine save")
      H.scene(fence) do
        File.readlines("Data/alola-primary-v01-verdant-first-den.csv",chomp:true).each do |row|
          d,x,y=row.split(",").map { |v| Integer(v) }
          N.step(d,[6032,x,y])
        end
        consent=$PokemonGlobal.instance_variable_get(BlueAlolaV01VerdantOffer::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(BlueAlolaV01VerdantOffer::FIELD,nil)
          act(:unavailable)
          A.need(H.commands==0,"trial encounter bypassed Ilima")
        ensure
          $PokemonGlobal.instance_variable_set(BlueAlolaV01VerdantOffer::FIELD,consent)
        end
        original=Marshal.dump($player.party)
        mon=$player.party.first
        $player.party.replace([mon])
        T.prep(mon,:GROWL,true)
        act(:retry)
        A.need(!D.state["won"] && H.commands>0,"first den defeat advanced the trial")
        prior_commands=H.commands
        T.prep(mon,:AURASPHERE)
        mon.level=24
        mon.calc_stats
        mon.heal
        act(:won)
        A.need(D.state["won"] && H.commands>prior_commands,"first den victory did not run native inputs")
        prior_commands=H.commands
        act(:already_won)
        A.need(H.commands==prior_commands,"first den replay launched another battle")
        $player.party.replace(Marshal.load(original))
      end
      A.need(INV.inventory==inv && File.binread(slot)==bytes && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"first den changed inventory or wrote before explicit QA save")
      marker=MARK
    else
      A.need(phase=="verdant_first_den_v01_cold" && A.position==D::AT && D.state["won"],"first den win lost on reopening")
      H.scene(fence) { act(:already_won) }
      A.need(H.commands.zero? && INV.inventory==inv && File.binread(slot)==bytes && Dir.empty?(fence),"cold den replay changed state")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
