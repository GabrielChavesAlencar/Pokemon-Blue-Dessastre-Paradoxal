# Ordinary Bede rematch on the exact signed Mine 2 scene, no first-mine override.
# Host provides a physical action/owner witness and the distinct typed catalog.
module BlueGalarMine2BedeOpponent
  MAP=7027
  EVENT=7370
  TYPE=:BLUE_GALAR_MINE2_BEDE
  RECORD=[TYPE,"Bede",0].freeze
  HOOK=:blue_galar_mine2_native_bede
  def self.bind(contact:,owner:)
    return nil unless [contact,owner].all?{|f|f.is_a?(Proc)}
    Match.new(contact,owner)
  end
  class Match
    def initialize(contact,owner)
      @contact,@owner=contact,owner
    end
    def run(request)
      return nil if @running||@last
      return nil unless request.is_a?(Hash)&&request.frozen?&&request[:scene]==:bede&&
        request.values_at(:map,:event)==[MAP,EVENT]&&same?(request)&&$game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring&&!$game_temp.waiting_trainer&&
        $game_temp.battle_rules.empty?&&$PokemonGlobal.partner.nil?&&$player.party.any?(&:able?)
      klass=GameData::TrainerType.try_get(TYPE)
      rec=GameData::Trainer.try_get(*RECORD)
      return nil unless klass&&klass.base_money==120&&rec&&rec.items.empty?
      foe=rec.to_trainer
      actual=foe.party.map{|p|[p.species,p.form==1 ? :galarian : (p.form==0 ? :base : :unknown),p.level].freeze}.freeze
      return nil unless foe.trainer_type==TYPE&&foe.items.empty?&&actual==BlueGalarMine2Story::BEDE&&
        pbConfirmMessage("Bede: Quer batalhar agora?")&&same?(request)
      txn={request:request,foe:foe,starts:0,outcomes:[]}
      @running=txn
      EventHandlers.add(:on_start_battle,HOOK,proc{
        txn[:starts]+=1 if @running.equal?(txn)&&same?(request)
      })
      EventHandlers.add(:on_end_battle,HOOK,proc{|decision,can_lose,*|
        txn[:outcomes]<<decision if @running.equal?(txn)&&can_lose==true&&same?(request)
      })
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      return nil unless TrainerBattle.start(foe)==true&&txn[:starts]==1&&txn[:outcomes]==[1]&&same?(request)
      @last={request:request,map:MAP,owner:request[:owner],starter:request[:starter],
        kind: :real_trainer_win,opponent: :mine2_bede,roster:actual,result:1,real_battle:true}.freeze
    ensure
      if txn && @running.equal?(txn)
        EventHandlers.remove(:on_start_battle,HOOK)
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules if $game_temp
        @running=nil
      end
    end
    def attest(request,receipt,who)
      return false unless receipt&&receipt.equal?(@last)&&receipt[:request].equal?(request)&&
        who.is_a?(Array)&&who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&
        who[2,2]==request.values_at(:owner,:starter)&&same?(request)
      @last=nil
      true
    end
    private
    def same?(request)
      who=@owner.call
      i=request[:interpreter]
      return false unless who.is_a?(Array)&&who.size==4&&$PokemonGlobal&&$player&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&who[2]==$player.id&&
        who[2,2]==request.values_at(:owner,:starter)&&$game_map&&$game_map.map_id==MAP&&
        i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?
      e=i.get_self
      e&&e.id==EVENT&&e.map_id==MAP&&e.trigger==0&&e.name=="GALAR_MINE2_STORY_BEDE"&&
        $game_map.events[EVENT].equal?(e)&&e.list.equal?(i.instance_variable_get(:@list))&&
        @contact.call($game_map,i,who)==true
    end
  end
  private_constant :Match
end
