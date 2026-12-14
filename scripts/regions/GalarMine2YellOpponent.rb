# Mine 2 stock multi battle. The Hop party belongs to a distinct NPC, never the save party.
# Party reference: https://bulbapedia.bulbagarden.net/wiki/Hop/Sword_and_Shield#Second_Multi_Battle_partner
module BlueGalarMine2YellOpponent
  MAP=7027
  EVENT=7373
  HOOK=:blue_galar_mine2_yell
  FOES=[[:BLUE_GALAR_MINE2_YELL_F,"Recruta",0],[:BLUE_GALAR_MINE2_YELL,"Recruta",0]].map(&:freeze).freeze
  def self.hop_party(starter)
    BlueGalarMine2Story.hop_party(starter)
  end
  def self.bind(contact:,owner:,initial_species:,hop:)
    return nil unless [contact,owner,initial_species,hop].all?{|f|f.is_a?(Proc)}
    return nil unless defined?(BattleCreationHelperMethods)&&
      BattleCreationHelperMethods.respond_to?(:prepare_battle)&&defined?(TrainerBattle)&&TrainerBattle.respond_to?(:start_core)
    unless @installed
      BattleCreationHelperMethods.singleton_class.prepend(PrepareWitness)
      @installed=true
    end
    Match.new(contact,owner,initial_species,hop)
  end
  def self.enter(session)
    return false if @running
    @running=session
    true
  end
  def self.leave(session)
    @running=nil if @running.equal?(session)
  end
  def self.observe(b)
    @running&.witness(b)
  end
  module PrepareWitness
    def prepare_battle(battle,*args,&block)
      value=super
      BlueGalarMine2YellOpponent.observe(battle)
      value
    end
  end
  class Match
    def initialize(contact,owner,initial,hop)
      @contact,@owner,@initial,@hop=contact,owner,initial,hop
    end
    def run(r)
      return nil if @txn||@last||!r.is_a?(Hash)||!r.frozen?||
        r.values_at(:map,:event,:scene)!=[MAP,EVENT,:yell]||!same?(r)||!$game_temp||
        $game_temp.in_battle||$game_temp.player_transferring||$game_temp.waiting_trainer||
        !$game_temp.battle_rules.empty?||$PokemonGlobal.partner||!$player.party.any?(&:able?)
      owner=@owner.call
      original=@initial.call(owner)
      expected=BlueGalarMine2YellOpponent.hop_party(original)
      return nil unless expected
      ally=@hop.call(owner,expected)
      return nil unless ally.is_a?(NPCTrainer)&&ally.name=="Hop"&&ally.id.is_a?(Integer)&&ally.id!=$player.id&&
        ally.party.map{|p|[p.species,p.level]}==expected&&ally.party.all?{|p|p.form==0&&p.able?}&&
        ally.party.map(&:object_id).uniq.size==3&&($player.party.map(&:object_id)&ally.party.map(&:object_id)).empty?
      foes=FOES.map{|id|record=GameData::Trainer.try_get(*id);record&.to_trainer}
      return nil unless foes.zip(FOES).all?{|f,k|f.is_a?(NPCTrainer)&&f.trainer_type==k[0]&&f.items.empty?}&&
        foes.map{|f|f.party.map{|p|[p.species,p.form==1 ? :galarian : (p.form==0 ? :base : :unknown),p.level]}}==BlueGalarMine2Story::YELL
      return nil unless same?(r)&&BlueGalarMine2YellOpponent.enter(self)
      g=$PokemonGlobal
      party=[ally.trainer_type,"Hop",ally.id,ally.party].freeze
      @txn={request:r,party:party,foes:foes,expected:expected,prepared:[],ends:[]}
      g.partner=party
      EventHandlers.add(:on_end_battle,HOOK,proc{|decision,can_lose,*|
        @txn[:ends]<<decision if @txn&&same?(r)&&g.partner.equal?(party)&&can_lose==true
      })
      setBattleRule("2v2","canLose","cannotRun","setStyle","outcomeVar",0)
      code=TrainerBattle.start_core(*foes)
      return nil unless code==1&&@txn[:prepared]==[true]&&@txn[:ends]==[1]&&same?(r)&&g.partner.equal?(party)
      @last={request:r,map:MAP,owner:r[:owner],starter:r[:starter],kind: :real_double_win,
        opponents:[:mine2_yell_a,:mine2_yell_b].freeze,foes:BlueGalarMine2Story::YELL,result:1,
        ally: :hop,battle_size:[2,2].freeze,ally_slots_distinct:true,ally_party_owner:ally.id,
        player_initial_species:original,ally_party:@txn[:prepared_party],
        ally_species:@txn[:prepared_party].map(&:first).freeze}.freeze
    ensure
      if party&&@txn&&@txn[:party].equal?(party)
        g.partner=nil if g.partner.equal?(party)
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules if $game_temp
        @txn=nil
        BlueGalarMine2YellOpponent.leave(self)
      end
    end
    def witness(b)
      txn=@txn
      return unless txn
      p=b.player
      foe=b.opponent
      ally=p && p[1]
      party=txn[:party]
      snapshot=ally&&ally.party.map{|mon|[mon.species,mon.level].freeze}.freeze
      txn[:prepared_party]=snapshot
      txn[:prepared]<<!!(same?(txn[:request])&&$PokemonGlobal.partner.equal?(party)&&
        b.sideSizes==[2,2]&&p.is_a?(Array)&&p.size==2&&p[0].equal?($player)&&ally&&ally.id==party[2]&&
        ally.party.equal?(party[3])&&snapshot==txn[:expected]&&foe.is_a?(Array)&&foe.size==2&&foe.zip(txn[:foes]).all?{|a,c|a.equal?(c)}&&
        b.party1starts==[0,$player.party.size]&&b.party2starts==[0,txn[:foes].first.party.size])
    end
    def attest(r,result,owner)
      return false unless result&&result.equal?(@last)&&result[:request].equal?(r)&&
        same?(r)&&owner==@owner.call
      @last=nil
      true
    end
    private
    def same?(r)
      who=@owner.call
      i=r[:interpreter]
      return false unless who.is_a?(Array)&&who.size==4&&$PokemonGlobal&&$player&&who[0].equal?($PokemonGlobal)&&
        who[1].equal?($player)&&who[2]==$player.id&&who[2,2]==r.values_at(:owner,:starter)&&
        $game_map&&$game_map.map_id==MAP&&i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?
      e=i.get_self
      e&&e.id==EVENT&&e.map_id==MAP&&e.name=="GALAR_MINE2_STORY_YELL"&&e.trigger==0&&
        $game_map.events[EVENT].equal?(e)&&e.list.equal?(i.instance_variable_get(:@list))&&
        @contact.call($game_map,i,who)==true
    end
  end
  private_constant :Match
end
