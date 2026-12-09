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

    def talk(saves,desired,try_loan: false)
      old=$scene
      scene=Scene_Map.new
      $scene=scene
      scene.send(:createSpritesets)
      Graphics.transition(0)
      HALA.define_singleton_method(:announce) do |line|
        HA.need([HALA::TEXT,HALA::FESTIVAL_TEXT].include?(line),"wrong Hala dialogue")
        AlolaPrimaryHalaProbe.announcements << line
      end
      self.announcements=[]
      answer=false
      prompts=0
      HALA.define_singleton_method(:confirm_loan) { prompts+=1; answer }
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[3]
        record=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        contents=Marshal.dump($bag)
        HA.need(actor && $game_map.events.keys.sort==[1,2,3,4] && HA.position==HALA::PLACE,"Iki handoff pose lost")
        before_state={unavailable: :new,reported: :received,festival_already_invited: :reported}.fetch(desired)
        earlier=$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)
        HA.need(REWARD.state==before_state,"unexpected state before report")
        action(actor,desired==:festival_already_invited ? :festival_loan_declined : desired)
        if desired==:reported
          current=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
          HA.need(REWARD.state==:reported && current==record.merge("stage"=>"reported") &&
            announcements==[HALA::TEXT] && earlier.nil? &&
            $PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD).nil?,
            "report failed or issued the festival invitation too early")
          action(actor,:festival_invited)
          current_invite=$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)
          check_invitation(current,current_invite)
          action(actor,:festival_loan_declined)
          HA.need(prompts==1 && $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD).nil?,
            "declining changed the loan record")
          HA.need(announcements==[HALA::TEXT,HALA::FESTIVAL_TEXT] &&
            current.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)) &&
            current_invite.equal?($PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)),
            "repeated Action rewrote the invitation or report")
        else
          check_invitation(record,earlier) if desired==:festival_already_invited
          HA.need(REWARD.state==before_state && announcements.empty? &&
            record.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)) &&
            earlier.equal?($PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)),
            "cold or early Action changed a record")
          HA.need(earlier.nil?,"early Action issued invitation") if desired==:unavailable
        end
        HA.need(Marshal.dump($bag)==contents,"report altered the inventory")
        if try_loan
          HA.need(desired==:festival_already_invited && prompts==1 &&
            $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD).nil?,"loan ran before saved invitation")
          untouched=REWARD.inventory.reject { |id,_| id==REWARD::STONE }
          answer=true
          action(actor,:festival_lent)
          loan=$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)
          HA.need(loan==earlier.merge("stage"=>"lent") && REWARD.inventory==untouched,
            "loan did not remove exactly the stone or preserve ownership")
          action(actor,:festival_already_lent)
          HA.need(prompts==2 && REWARD.inventory==untouched &&
            loan.equal?($PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)), "loan repeated")
        end
      end
    ensure
      scene.send(:disposeSpritesets) if scene
      $scene=old
    end

    def check_invitation(report,invitation)
      HA.need(invitation==report.slice("owner","edition","starter").merge(
        "key"=>AlolaIkiFestival::MATCH,"stage"=>"invited"), "wrong festival invitation owner")
    end

    def cold?; ENV.fetch("BLUE_ALOLA_HOME6027_PHASE").start_with?("haucold_"); end
  end

  module Iki
    def town_ids; [1,2,3,4]; end
    def before_mahalo_walk(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-hala_north.csv",saves)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :festival_already_invited : :unavailable)
    end
    def after_mahalo_walk(saves)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :festival_already_invited : :reported,
        try_loan: AlolaPrimaryHalaProbe.cold?)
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
