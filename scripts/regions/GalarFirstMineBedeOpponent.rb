# Scoped ordinary Bede battle for the first Galar Mine, never the Mine 2 roster.
module BlueGalarFirstMineBedeOpponent
  MAP=7026
  EVENT=7359
  TYPE=:BLUE_GALAR_MINE_BEDE
  def self.bind(verify_contact:,verify_owner:)
    return nil if @fn||![verify_contact,verify_owner].all?{|f|f.is_a?(Proc)}
    @fn=Match.new(verify_contact,verify_owner)
    @fn.method(:run).to_proc
  end
  def self.authored_opponents?(foes);@fn&&@fn.authored?(Array(foes));end
  def self.authored_payout?(trainer);authored_opponents?([trainer]);end
  class Match
    def initialize(contact,owner);@contact,@owner=contact,owner;end
    def authored?(foes)
      !!(@running&&foes.size==1&&foes.first.equal?(@running[:foe])&&same?(@running[:who],@running[:i]))
    end
    def run(key,roster,who,i)
      return nil if @running||key!=BlueGalarFirstMineStory::BEDE||roster!=BlueGalarFirstMineStory::TEAM||!same?(who,i)||
        !$game_temp||$game_temp.in_battle||$game_temp.waiting_trainer||!$game_temp.battle_rules.empty?||
        !who[0].partner.nil?||!who[1].party.any?(&:able?)
      klass=GameData::TrainerType.try_get(TYPE)
      rec=GameData::Trainer.try_get(*key)
      return nil unless klass&&klass.base_money==120&&rec&&rec.items.empty?
      foe=rec.to_trainer
      actual=foe.party.map{|p|[p.species,p.level,p.form]}
      return nil unless foe.trainer_type==TYPE&&foe.items.empty?&&actual==roster
      return nil unless pbConfirmMessage("Bede: Quero ver o que você sabe fazer.")&&same?(who,i)
      txn={foe:foe,who:who,i:i,starts:0,observed:[]}
      @running=txn
      EventHandlers.add(:on_start_battle,:blue_galar_first_mine_native_bede,proc{
        txn[:starts]+=1 if @running.equal?(txn)&&same?(who,i)
      })
      EventHandlers.add(:on_end_battle,:blue_galar_first_mine_native_bede,proc{|decision,can_lose,*|
        txn[:observed]<<decision if @running.equal?(txn)&&can_lose==true&&same?(who,i)
      })
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      result=TrainerBattle.start(foe)
      return nil unless result==true&&txn[:starts]==1&&txn[:observed]==[1]&&same?(who,i)
      {player:who[1],trainer:key,roster:actual.map(&:freeze).freeze,stock_result:1,from_native_battle:true}.freeze
    ensure
      if txn&&@running.equal?(txn)
        EventHandlers.remove(:on_start_battle,:blue_galar_first_mine_native_bede)
        EventHandlers.remove(:on_end_battle,:blue_galar_first_mine_native_bede)
        $game_temp.clear_battle_rules if $game_temp
        @running=nil
      end
    end
    private
    def same?(who,i)
      return false unless who.is_a?(Array)&&who.size==4&&who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&
        who[2]==$player.id&&@owner.call(who)==true&&$game_map&&$game_map.map_id==MAP&&i&&$game_system&&
        i.equal?($game_system.map_interpreter)&&i.running?
      e=i.get_self
      e&&e.id==EVENT&&e.trigger==0&&e.name=="GALAR_G03_FIRST_MINE_BEDE"&&$game_map.events[EVENT].equal?(e)&&
        e.list.equal?(i.instance_variable_get(:@list))&&@contact.call($game_map,i,who)==true
    end
  end
  private_constant :Match
end
