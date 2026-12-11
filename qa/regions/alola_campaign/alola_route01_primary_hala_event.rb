# frozen_string_literal: true
require_relative "alola_route01_primary_nebby_reward"
require_relative "alola_route01_primary_festival_admission"

module BlueAlolaPrimaryHalaHandoff
  HA=BlueAlolaFirstHauPrimary
  REWARD=BlueAlolaPrimaryNebbyReward
  CALL="BlueAlolaPrimaryHalaHandoff.interact"
  PLACE=[6000,14,2].freeze
  CHARACTER=BlueAlolaPrimaryNebbyEntry::CHARACTER
  TEXT="Hala: Obrigado por ajudar Lillie e Nebby."
  FESTIVAL_TEXT="Hala: Venha ao festival de Iki. Hau está esperando por você."
  POKEDEX_TEXT="Hala: O Professor Kukui tem algo para você."
  FESTIVAL_FIELD=:@blue_alola_primary_festival_invitation
  LOAN_FIELD=:@blue_alola_primary_festival_loan
  VICTORY_FIELD=:@blue_alola_primary_festival_victory
  RING_FIELD=:@blue_alola_primary_festival_ring
  RING=:ZPOWERRING
  RING_TEXT="Hala: Aqui está seu Anel Z de Poder, feito com a Pedra Cintilante."
  LOAN_TEXT="Hala: Pode me emprestar a Pedra Cintilante para o festival?"

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def owns?
      map=$game_map
      return false unless map&.map_id==6000 && $game_player.direction==6 && pbMapInterpreter.running?
      geometry=case [map.width,map.height]
      when [29,27] then [PLACE,15,13,CHARACTER,CHARACTER]
      when [40,38] then [[6000,17,2],18,16,"AlolaV01HalaKanto","AlolaV01LillieKanto"]
      end
      return false unless geometry
      place,hala_x,lillie_x,hala_sprite,lillie_sprite=geometry
      return false unless HA.position==place
      hala,lillie=map.events.values_at(3,4)
      return false unless hala && lillie && pbMapInterpreter.get_self.equal?(hala) &&
        [hala.id,hala.name,hala.character_name,hala.x,hala.y,hala.trigger]==[3,"Alola: Hala em Iki",hala_sprite,hala_x,2,0] &&
        [lillie.id,lillie.name,lillie.character_name,lillie.x,lillie.y,lillie.trigger]==[4,"Alola: Lillie em Iki",lillie_sprite,lillie_x,2,0]
      list=hala.list
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[] &&
        lillie.list && lillie.list.map(&:code)==[0]
    end

    def interact
      if loan_record_owned?
        return @last_result=grant_festival_ring
      end
      result=report
      result=invite_to_festival if result==:already_reported
      @last_result=(result==:festival_already_invited ? lend_festival_stone : result)
    end

    def report
      return :unavailable unless owns?
      status=REWARD.state
      return :already_reported if status==:reported
      return :unavailable unless status==:received
      old=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      $PokemonGlobal.instance_variable_set(REWARD::FIELD,old.merge("stage"=>"reported").freeze)
      announce(TEXT)
      :reported
    end

    def invite_to_festival
      return :unavailable unless owns? && REWARD.state==:reported
      if [$game_map.width,$game_map.height]==[40,38] && !BlueAlolaPrimaryIkiPokedex.owned_record?
        announce(POKEDEX_TEXT)
        return :pokedex_pending
      end
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      return :unavailable unless journey.is_a?(Hash) && $player && journey["trainer"]==$player.id
      current=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      gate=BlueAlolaPrimaryFestivalAdmission.build(journey:journey,hau:HA.receipt,report:current,
        presented_report:current,inventory:REWARD.inventory)
      return :unavailable unless gate && gate.stage==:reported
      expected=current.slice("owner","edition","starter").merge(
        "key"=>AlolaIkiFestival::MATCH,"stage"=>"invited").freeze
      prior=$PokemonGlobal.instance_variable_get(FESTIVAL_FIELD)
      return (prior==expected ? :festival_already_invited : :unavailable) if prior
      $PokemonGlobal.instance_variable_set(FESTIVAL_FIELD,expected)
      announce(FESTIVAL_TEXT)
      :festival_invited
    end

    def loan_owner
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      report=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      win=HA.receipt
      return nil unless journey.is_a?(Hash) && $player && journey["trainer"]==$player.id &&
        report.is_a?(Hash) && report["key"]==REWARD::KEY && report["stage"]=="reported" &&
        win.is_a?(Hash) && win["outcome"]=="win" &&
        %w[owner edition starter].all? { |k| win[k].is_a?(String) && report[k]==win[k] } &&
        %w[owner edition].all? { |k| journey[k]==win[k] }
      owner=report.slice("owner","edition","starter").merge("key"=>AlolaIkiFestival::MATCH)
      invitation=$PokemonGlobal.instance_variable_get(FESTIVAL_FIELD)
      invitation==owner.merge("stage"=>"invited") ? owner : nil
    end

    def loan_record_owned?
      return false unless owns? && $bag && $bag.quantity(REWARD::STONE)==0
      owner=loan_owner
      owner && $PokemonGlobal.instance_variable_get(LOAN_FIELD)==owner.merge("stage"=>"lent")
    end

    def lend_festival_stone
      return :unavailable unless owns? && REWARD.state==:reported &&
        !$PokemonGlobal.instance_variable_get(LOAN_FIELD)
      owner=loan_owner
      return :unavailable unless owner
      report=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      before=REWARD.inventory
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      gate=BlueAlolaPrimaryFestivalAdmission.build(journey:journey,hau:HA.receipt,report:report,
        presented_report:report,inventory:before)
      return :unavailable unless gate && gate.stage==:reported
      return :festival_loan_declined unless confirm_loan
      return :unavailable unless owns? && loan_owner==owner && REWARD.inventory==before &&
        report.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD))
      return :unavailable unless $bag.remove(REWARD::STONE,1)
      after=REWARD.inventory
      unless gate.lend_stone(handoff:report,actor: :HALA,before:before,after:after)
        raise "Unable to restore rejected festival loan" unless $bag.add(REWARD::STONE,1)
        raise "Unexpected festival inventory changed"
      end
      $PokemonGlobal.instance_variable_set(LOAN_FIELD,owner.merge("stage"=>"lent").freeze)
      :festival_lent
    end

    def grant_festival_ring
      return :unavailable unless loan_record_owned?
      owner=loan_owner
      victory=$PokemonGlobal.instance_variable_get(VICTORY_FIELD)
      return :festival_already_lent if victory.nil?
      return :unavailable unless victory==owner.merge("stage"=>"won")
      receipt=owner.merge("stage"=>"ring_delivered").freeze
      prior=$PokemonGlobal.instance_variable_get(RING_FIELD)
      return (prior==receipt && $bag.quantity(RING)==1 ? :festival_ring_claimed : :unavailable) if prior
      item=GameData::Item.try_get(RING)
      return :festival_ring_unavailable unless item && item.is_key_item? && item.has_flag?("ZRing")
      before=REWARD.inventory
      return :unavailable if before.key?(RING) || before.key?(REWARD::STONE)
      return :festival_ring_unavailable unless $bag.add(RING,1)
      unless REWARD.inventory==before.merge(RING=>1)
        raise "Unable to undo rejected Z-Power Ring delivery" unless $bag.remove(RING,1)
        raise "Z-Power Ring delivery changed unexpected inventory"
      end
      $PokemonGlobal.instance_variable_set(RING_FIELD,receipt)
      announce(RING_TEXT)
      :festival_ring_delivered
    end

    def confirm_loan
      pbConfirmMessage(LOAN_TEXT)
    end

    def announce(line)
      pbMessage(line)
    end
  end
end

# Stock Pokédex possession; the Rotom upgrade is a separate lab interaction.
module BlueAlolaPrimaryIkiPokedex
  HA=BlueAlolaFirstHauPrimary
  REWARD=BlueAlolaPrimaryNebbyReward
  PLACE=[6000,15,3].freeze
  V01_PLACE=[6000,17,3].freeze
  V01_SPRITE="AlolaV01IkiKukuiKanto"
  FIELD=:@blue_alola_primary_iki_pokedex
  NAME="Alola: Kukui em Iki"
  CALL="BlueAlolaPrimaryIkiPokedex.interact"
  TEXT="Kukui: Aqui está o seu Pokédex. Use para registrar os Pokémon que encontrar."

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def owns_actor?
      map=$game_map
      return false unless map&.map_id==6000 && $game_player.direction==6 && pbMapInterpreter.running?
      place,sprite=case [map.width,map.height]
      when [29,27] then [PLACE,BlueAlolaPrimaryNebbyEntry::CHARACTER]
      when [40,38] then [V01_PLACE,V01_SPRITE]
      else return false
      end
      return false unless HA.position==place
      actor=map.events[6]
      return false unless actor && pbMapInterpreter.get_self.equal?(actor) && !actor.through &&
        [actor.id,actor.name,actor.x,actor.y,actor.trigger]==[6,NAME,place[1]+1,place[2],0] &&
        actor.character_name==sprite
      list=actor.list
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[]
    end

    # Validate persistent ownership separately from the live handoff.
    # After the festival the stone is no longer in the bag.
    def expected_record
      player=$player
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      report=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      win=HA.receipt
      return nil unless player && journey.is_a?(Hash) && journey["trainer"]==player.id &&
        report.is_a?(Hash) && report.size==5 && report["key"]==REWARD::KEY && report["stage"]=="reported" &&
        win.is_a?(Hash) && win["outcome"]=="win" &&
        %w[owner edition starter].all? { |key| win[key].is_a?(String) && win[key]==report[key] } &&
        %w[owner edition].all? { |key| journey[key]==report[key] }
      report.slice("owner","edition","starter").merge(
        "key"=>"alola:usum:iki:pokedex","trainer"=>player.id,"stage"=>"received").freeze
    end

    def owned_record?
      expected=expected_record
      expected && $player.has_pokedex.equal?(true) && $player.pokedex.is_a?(Player::Pokedex) &&
        $PokemonGlobal.instance_variable_get(FIELD)==expected
    end

    def eligible_record
      expected_record if REWARD.state==:reported
    end

    def interact
      @last_result=deliver
    end

    def deliver
      return :unavailable unless owns_actor?
      expected=eligible_record
      return :unavailable unless expected && $player.pokedex.is_a?(Player::Pokedex)
      prior=$PokemonGlobal.instance_variable_get(FIELD)
      return (prior==expected && $player.has_pokedex==true ? :already_received : :invalid_prior) unless prior.nil?
      return :already_owned_without_receipt unless $player.has_pokedex==false
      $player.has_pokedex=true
      $PokemonGlobal.instance_variable_set(FIELD,expected)
      announce(TEXT)
      :received
    end

    def announce(line); pbMessage(line); end
  end
end
