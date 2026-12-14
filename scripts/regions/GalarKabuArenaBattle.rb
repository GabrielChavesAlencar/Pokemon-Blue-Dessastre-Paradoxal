# Signed Kabu arena contact and stock boss/result interface.
# Kabu intentionally stays closed when the scoped opponent Dynamax support is absent.
module BlueGalarKabuArenaBattle
  MAP=7103
  EVENT=7342
  HOOK=:blue_galar_kabu_leader
  def self.bind(owner:,arena:,catalog:,mission:,profile:,badge_award:,route_reward:,ledger:,phase:)
    return nil unless [owner,arena,catalog,mission,profile,badge_award,route_reward,phase].all?{|p|p.is_a?(Proc)}&&
      [:observe,:badge?,:won?,:mission?].all?{|name|ledger.respond_to?(name)}
    Fight.new(owner,arena,catalog,mission,profile,badge_award,route_reward,ledger,phase)
  end
  def self.publish!(candidate)
    return false if @active||!candidate.is_a?(Fight)
    @active=candidate
    true
  end
  def self.interact(i)
    return @active.challenge!(i) if @active&&@active.claims?
    BlueGalarMotostokeArenaGate.talk(:rose,i) if defined?(BlueGalarMotostokeArenaGate)
  end
  class Fight
    def initialize(owner,arena,catalog,mission,profile,award,reward,ledger,phase)
      @owner,@arena,@catalog,@mission,@profile,@award,@reward,@ledger,@phase=
        owner,arena,catalog,mission,profile,award,reward,ledger,phase
    end
    def claims?
      o=current
      !!(o&&@phase.call(o)==:fire_challenge)
    end
    # Host must pass the consumed, stock mission-to-arena arrival on this
    # exact current map. No shortcut from the opening ceremony.
    def admit!(receipt)
      o=current
      return false unless o&&receipt.is_a?(Hash)&&receipt.frozen?&&
        receipt.values_at(:role,:owner)==[MAP,o]&&receipt[:native_map].equal?($game_map)&&
        receipt[:ticket].is_a?(Hash)&&receipt[:ticket][:key]==:mission_to_arena&&@ledger.mission?(:kabu)==true&&
        @mission.call(receipt,o)==true&&@arena.call(:arrival,$game_map,receipt,o)==true
      @arrival=[o,receipt].freeze
      true
    end
    def challenge!(i)
      o=current
      return :closed if @busy||!claims?||!o||!@arrival||@arrival[0]!=o||!contact?(i,o)
      return @reward.call(:kabu,i,o) if @ledger.badge?(:kabu)==true
      return grant(i,o) if @ledger.won?(:kabu)==true
      return :closed unless $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&
        !$game_temp.waiting_trainer&&$game_temp.battle_rules.empty?&&$PokemonGlobal.partner.nil?&&
        $player.party.any?(&:able?)
      key=BlueGalarFirstThreeGyms::TRAINERS.fetch(:kabu)
      rec=GameData::Trainer.try_get(*key)
      return :closed unless rec&&rec.items.empty?&&@catalog.call(key,rec)==true
      foe=rec.to_trainer
      real=foe.party.map{|mon|[mon.species,mon.level,mon.form].freeze}.freeze
      return :closed unless foe.trainer_type==key[0]&&foe.items.empty?&&real==BlueGalarFirstThreeGyms::TEAMS.fetch(:kabu)
      policy=@profile.call(:prepare,foe,o,i)
      return :closed unless policy.is_a?(Hash)&&policy.frozen?&&policy[:ace].equal?(foe.party.last)&&
        policy[:role]==:kabu&&policy[:mode]==:gigantamax&&policy[:ready]==true
      return :declined unless pbConfirmMessage("Kabu: Pronto para o desafio final de Motostoke?")&&contact?(i,o)
      @busy=true
      start=0;outcomes=[]
      EventHandlers.add(:on_start_battle,HOOK,proc{start+=1 if contact?(i,o)})
      EventHandlers.add(:on_end_battle,HOOK,proc{|result,can_lose,*|
        outcomes<<result if can_lose==true&&contact?(i,o)
      })
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      decision=TrainerBattle.start_core(foe)
      return :retry unless decision==1&&start==1&&outcomes==[1]&&contact?(i,o)&&
        @profile.call(:confirm,policy,o,i)==true
      proof={owner:o[2],starter:o[3],map:MAP,result:1,trainer:key,roster:real}.freeze
      unless witness(:battle,proof,o,i)
        return :retry
      end
      @victory=[o,proof].freeze
      grant(i,o)
    ensure
      if start
        EventHandlers.remove(:on_start_battle,HOOK)
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules if $game_temp
      end
      @busy=false if start
      @profile.call(:close,policy,o,i) if policy
    end
    def attests?(kind,gym,proof,o)
      f=@receipt
      !!(gym==:kabu&&f&&f[0]==kind&&f[1].equal?(proof)&&f[2]==o&&contact?(f[3],o))
    end

    private
    def witness(kind,proof,o,i)
      @receipt=[kind,proof,o,i].freeze
      @ledger.observe(kind,:kabu,proof)==true
    ensure
      @receipt=nil
    end
    def grant(i,o)
      return :retry unless contact?(i,o)
      badge=BlueGalarFirstThreeGyms::BADGES.fetch(:kabu)
      permit={owner:o[2],starter:o[3],received:badge,map:MAP}.freeze
      # The host reconciles the regional badge grant with the ledger; the
      # post-Kabu route gate reads that ledger, never a menu or a generic flag.
      return :retry unless @award.call(o,i,badge)==true&&contact?(i,o)&&witness(:badge,permit,o,i)
      @victory=nil
      @reward.call(:kabu,i,o)
    end
    def current
      o=@owner.call
      return nil unless $game_map&&$game_map.map_id==MAP&&$PokemonGlobal&&$player&&
        o.is_a?(Array)&&o.size==4&&o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&
        o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def contact?(i,o)
      return false unless current==o&&i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[20,12,8]
      e=i.get_self
      e&&e.id==EVENT&&e.map_id==MAP&&e.trigger==0&&[e.x,e.y]==[20,11]&&
        e.name=="GALAR_CEREMONY_ROSE"&&$game_map.events[EVENT].equal?(e)&&e.list.equal?(i.instance_variable_get(:@list))&&
        @arena.call(:contact,$game_map,i,o)==true
    end
  end
  private_constant :Fight
end
