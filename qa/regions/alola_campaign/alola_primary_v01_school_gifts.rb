# frozen_string_literal: true
# Pending School quest reward adapter; native and full-bag checks required.
require_relative "alola_primary_v01_school_story"

module BlueAlolaV01SchoolGifts
  S=BlueAlolaV01School
  H=BlueAlolaPrimaryHalaHandoff
  FIELD=:@blue_alola_v01_school_rewards
  QUANTITIES={intro:1,mia:3,joseph:1,emily:5}.freeze

  class << self
    def candidate(role)
      special={intro: :EXPSHARE,mia: :ORANBERRY,emily: :GREATBALL}[role]
      return special if special && GameData::Item.exists?(special)
      return nil unless role==:joseph
      machines=[]
      GameData::Item.each { |x| machines << x.id if x.is_machine? && x.move==:WORKUP }
      machines.uniq!
      machines.first if machines.size==1
    end

    def received?(role)
      return false unless QUANTITIES.key?(role) && S.welcomed? && (item=candidate(role))
      owner=S.seal("alola:usum:school:gifts")
      ledger=$PokemonGlobal.instance_variable_get(FIELD)
      owner && ledger.is_a?(Hash) && ledger[role]==owner.merge(
        "role"=>role.to_s,"item"=>item.to_s,"quantity"=>QUANTITIES.fetch(role))
    end

    def grant(role)
      return :unavailable unless QUANTITIES.key?(role) && $bag && S.welcomed?
      row=role==:intro ? S::HOST : S::TRAINERS.fetch(role)
      command=role==:intro ? S::INTRO_CALL : S::CALL
      actor=S.at_owned_event?(row,command)
      return :unavailable unless actor
      state=S.progress($PokemonGlobal.instance_variable_get(S::WINS))
      return :unavailable unless state && (role==:intro || state.checkpoint.fetch("wins").include?(role.to_s))
      owner=S.seal("alola:usum:school:gifts")
      item=candidate(role)
      return :missing_catalog unless item
      n=QUANTITIES.fetch(role)
      stored=$PokemonGlobal.instance_variable_get(FIELD)
      return :unavailable if stored && (!stored.is_a?(Hash) ||
        stored.keys.any? { |k| !QUANTITIES.key?(k) } ||
        stored.any? { |k,v| v!=owner.merge("role"=>k.to_s,"item"=>candidate(k)&.to_s,
          "quantity"=>QUANTITIES[k]) })
      ledger=stored || {}
      return :already_granted if ledger.key?(role)
      receipt=owner.merge("role"=>role.to_s,"item"=>item.to_s,"quantity"=>n).freeze
      before=H::REWARD.inventory
      # An already-owned Exp. Share must not duplicate or toggle Blue's XP rule.
      if role==:intro && before.fetch(item,0)>0
        $PokemonGlobal.instance_variable_set(FIELD,ledger.merge(role=>receipt).freeze)
        return :already_owned
      end
      return :bag_full unless $bag.can_add?(item,n)
      return :unavailable unless S.at_owned_event?(row,command).equal?(actor) &&
        $PokemonGlobal.instance_variable_get(FIELD).equal?(stored) && H::REWARD.inventory==before
      return :bag_full unless $bag.add(item,n)
      after=H::REWARD.inventory
      unless after==before.merge(item=>before.fetch(item,0)+n)
        raise "School reward rollback failed" unless $bag.remove(item,n) && H::REWARD.inventory==before
        return :unavailable
      end
      $PokemonGlobal.instance_variable_set(FIELD,ledger.merge(role=>receipt).freeze)
      if role==:emily
        delta=S.seal("alola:usum:school:emily_delta").merge("before"=>before.fetch(item,0),"after"=>after.fetch(item)).freeze
        $PokemonGlobal.instance_variable_set(:@blue_alola_v01_school_emily_prize_delta,delta)
      end
      pbMessage("Você recebeu #{n} × #{GameData::Item.get(item).name}.")
      :granted
    end
  end
end
