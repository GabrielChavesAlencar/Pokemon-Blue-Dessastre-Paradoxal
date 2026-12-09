# frozen_string_literal: true
require_relative "alola_route01_primary_stone_native"
require_relative "alola_route01_primary_hala_event"

module AlolaPrimaryHalaProbe
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  REWARD=BlueAlolaPrimaryNebbyReward
  MARK="ALOLA_PRIMARY_HALA_LIVE_OK"
  COLD="ALOLA_PRIMARY_HALA_COLD_OK"


  # This run proves the real PBS compiler and the data loaded by later Game.exe
  # processes. It never uses the stone probe's in-memory catalog substitute.
  module CompiledStone
    def ensure_catalog
      item_class = GameData::Item
      item = item_class.try_get(REWARD::STONE)
      if !item
        phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
        HA.need(phase == "hau_rowlet", "compiled stone missing after reopening")
        source = File.expand_path(ENV.fetch("BLUE_ALOLA_ITEM_SOURCE"))
        target = "Data/items.dat"
        HA.need(File.file?(source) && File.basename(source) == "items_alola_route01.txt" &&
          File.file?(target), "missing authored PBS or compiled catalog")
        disk = File.binread(target)
        catalog = item_class::DATA.dup
        begin
          Compiler.compile_items(source)
          fragment = item_class::DATA.dup
          HA.need(fragment.keys == [REWARD::STONE], "unexpected entries in Alola PBS fragment")
          item_class::DATA.replace(catalog.merge(fragment))
          Compiler.validate_all_compiled_items
          item_class.save
          item_class.load
          original = item_class::DATA.reject { |id, _| id == REWARD::STONE }
          HA.need(Marshal.dump(original) == Marshal.dump(catalog), "existing compiled items changed")
          item = item_class.get(REWARD::STONE)
          puts "ALOLA_PRIMARY_STONE_PBS_COMPILED_OK"
        rescue Exception
          File.binwrite(target, disk)
          item_class::DATA.replace(catalog)
          raise
        end
      end
      HA.need(item.is_key_item? && item.pocket == item_class.get(:TOWNMAP).pocket &&
        item.real_name == "Pedra Cintilante", "the authorial compiled key item did not load")
      puts "ALOLA_PRIMARY_STONE_PBS_RELOADED_OK"
    end
  end

  class << self
    attr_accessor :announcements

    def action(actor,expected)
      HALA.clear
      $game_player.turn_generic(6)
      HA.need($game_player.check_event_trigger_there([0]) && actor.starting,"Hala Action did not trigger")
      limit=System.uptime+12
      loop do
        Graphics.update
        Input.update
        $scene.update
        break if HALA.last_result && !actor.starting && !pbMapInterpreter.running?
        HA.need(System.uptime<limit,"Hala native interpreter timed out")
      end
      HA.need(HALA.last_result==expected && HA.position==HALA::PLACE && !$game_temp.player_transferring,
        "Hala result expected #{expected}, got #{HALA.last_result.inspect}")
    end

    def talk(saves,desired)
      old=$scene
      scene=Scene_Map.new
      $scene=scene
      scene.send(:createSpritesets)
      Graphics.transition(0)
      HALA.define_singleton_method(:announce) do |line|
        HA.need(line==HALA::TEXT,"wrong report dialogue")
        AlolaPrimaryHalaProbe.announcements+=1
      end
      self.announcements=0
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[3]
        record=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        contents=Marshal.dump($bag)
        HA.need(actor && $game_map.events.keys.sort==[1,2,3,4] && HA.position==HALA::PLACE,"Iki handoff pose lost")
        before_state={unavailable: :new,reported: :received,already_reported: :reported}.fetch(desired)
        HA.need(REWARD.state==before_state,"unexpected state before report")
        action(actor,desired)
        if desired==:reported
          current=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
          HA.need(REWARD.state==:reported && current==record.merge("stage"=>"reported") && announcements==1,
            "report failed or rewrote reward ownership")
          action(actor,:already_reported)
          HA.need(announcements==1 && current.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)),
            "duplicate Hala handoff")
        else
          HA.need(REWARD.state==before_state && announcements==0 &&
            record.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)),"cold or early report changed the record")
        end
        HA.need(Marshal.dump($bag)==contents,"report altered the inventory")
      end
    ensure
      scene.send(:disposeSpritesets) if scene
      $scene=old
    end

    def cold?; ENV.fetch("BLUE_ALOLA_HOME6027_PHASE").start_with?("haucold_"); end
  end

  module Iki
    def town_ids; [1,2,3,4]; end
    def before_mahalo_walk(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-hala_north.csv",saves)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :already_reported : :unavailable)
    end
    def after_mahalo_walk(saves)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :already_reported : :reported)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-hala_south.csv",saves)
    end
  end

  module Stone
    def cold_reward_state; :reported; end
  end

  module Marks
    def win_marker; AlolaPrimaryHalaProbe::MARK; end
    def cold_marker; AlolaPrimaryHalaProbe::COLD; end
  end
end

AlolaPrimaryNebbyRewardProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::CompiledStone)
AlolaPrimaryIkiProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Iki)
AlolaPrimaryNebbyProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Stone)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Marks)
