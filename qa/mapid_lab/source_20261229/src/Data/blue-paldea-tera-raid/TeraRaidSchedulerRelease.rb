# Pilot-only battle scheduler. No native game state or saves are written here.
module BluePaldeaTeraRaid
  class PilotTiming
    # The source exposes AI interval=17, random=6. Exact SV time scheduling
    # formula is not established; this is an explicit 2D pilot cadence.
    def initialize(rng)
      @rng=rng
    end
    def first(actor)
      actor==0 ? 0.0 : 1.0+@rng.rand(6)
    end
    def after(actor, action)
      actor==0 ? 0.0 : 17.0+@rng.rand(6)
    end
  end
  class Scheduler
    attr_reader :outcome,:events,:charges,:cheers_left,:revive_at,:ko_count,:participants
    BOSS=4
    HEAL=[[20,30],[30,25],[40,20],[50,15],[75,7],[100,3]].freeze
    def initialize(combat:, profile:, levels:, timing:, rng: Random.new, clock: nil, move_resolver: nil)
      @combat=combat
      @profile=profile
      @levels=levels.map{|x|Integer(x)}.freeze
      raise ArgumentError,"four real participant levels required" unless @levels.size==4 && @levels.all?{|n|n>0}
      @limit=Integer(get(profile,:timer_seconds)); @boss_level=Integer(get(profile,:battle_level))
      raise ArgumentError,"invalid timer or boss level" unless @limit>0 && @boss_level>0
      @clock=clock || ->{Process.clock_gettime(Process::CLOCK_MONOTONIC)}
      @rng=rng; @timing=timing; @move_resolver=move_resolver
      @participants=(0..3).to_a.freeze
      @events=[]; @outcome=:running; @started=@clock.call.to_f; @last=@started
      @penalty=0; @paused_total=0.0;@shield_pause_started=nil; @charges=Array.new(4,0); @terastal=Array.new(4,false)
      @cheers_left=Array.new(4,3); @revive_at=Array.new(4,nil); @ko_count=Array.new(4,0)
      @due=@participants.map{|actor|@started+Float(@timing.first(actor))}
      @requests={}; @shield_state=:inactive; @shield_start_hp=nil
      @command_rounds=0;@shield_started_this_round=false;@skip_reply=Array.new(4,false)
      @shield=get(profile,:shield)||{}
      @actions=(get(profile,:extra_actions)||[]).map{|a|a.dup}
      @script={}; @actions.each do |a|
        id=Integer(get(a,:index)); raise ArgumentError,"duplicate scripted action" if @script.key?(id)
        kind=get(a,:kind).to_s
        raise ArgumentError,"unresolved scripted move #{id}" if kind=="move" && get(a,:move_id).to_i<=0
        raise ArgumentError,"unknown scripted kind #{kind}" unless %w[move reset_boss reset_players drain_tera].include?(kind)
        @script[id]=:pending
      end
      raise ArgumentError,"boss HP unavailable" unless @combat.totalhp(BOSS)>0 && @combat.hp(BOSS)>0
      @participants.each{|a|raise ArgumentError,"inactive participant #{a}" if @combat.fainted?(a)}
      emit(:start,limit:@limit)
    end
    def get(hash,key)
      hash.key?(key) ? hash[key] : hash[key.to_s]
    end
    def now
      t=@clock.call.to_f
      @last=[t,@last].max
    end
    def remaining
      return @terminal_remaining unless @terminal_remaining.nil?
      elapsed=now-@started-@paused_total
      elapsed-=now-@shield_pause_started if @shield_pause_started
      [@limit-elapsed-@penalty,0.0].max
    end
    def remaining_pct
      remaining*100.0/@limit
    end
    def boss_pct
      @combat.hp(BOSS)*100.0/@combat.totalhp(BOSS)
    end
    def shield?
      @shield_state==:active
    end
    def tera_ready?(actor)
      @outcome==:running && !@revive_at[actor] && !@terastal[actor] &&
        @charges[actor]>=3 && @combat.can_terastal?(actor)
    end
    def acknowledge_shield
      return false unless @shield_pause_started && @outcome==:running
      @paused_total+=now-@shield_pause_started;@shield_pause_started=nil
      emit(:shield_ready);true
    end
    def shield_handshake_pending?;!@shield_pause_started.nil?;end
    def human_ready?
      !shield_handshake_pending? && @outcome==:running && remaining>0 && !@revive_at[0] && !@combat.fainted?(0) &&
        !@requests.key?(0) && now>=@due[0]
    end
    def request_attack(index,terastal:false)
      return false unless human_ready? && index.is_a?(Integer) && index>=0
      return false if terastal && !tera_ready?(0)
      @requests[0]=[:attack,index,terastal]; true
    end
    def request_cheer(kind)
      return false unless human_ready? && @cheers_left[0]>0 && [:attack,:defense,:heal].include?(kind)
      @requests[0]=[:cheer,kind,false];true
    end
    def emit(type,**data)
      @events << data.merge(type:type,seconds:remaining.round(3)).freeze
    end
    def drain_events
      out=@events.dup;@events.clear;out
    end
    def end!(outcome)
      return if @outcome!=:running
      @terminal_remaining=remaining
      @outcome=outcome; @requests.clear;emit(:finish,outcome:outcome)
    end
    def abandon
      end!(:abandoned)
    end
    def float32(value)
      [value].pack("f").unpack("f")[0]
    end
    def human_ko_penalty
      mean=float32(@levels.sum.to_f/4.0)
      float32(float32(float32(@limit*0.125)*mean)/@boss_level).to_i
    end
    def detect_faints
      @participants.each do |a|
        next unless @combat.fainted?(a) && @revive_at[a].nil?
        @ko_count[a]+=1
        delay=[5*@ko_count[a],30].min
        penalty=(a==0 ? human_ko_penalty : 0)
        @penalty+=penalty; @requests.delete(a); @revive_at[a]=now+delay
        emit(:faint,actor:a,delay:delay,penalty:penalty)
      end
    end
    def revive_due
      @participants.each do |a|
        next unless @revive_at[a] && now>=@revive_at[a]
        @combat.revive(a)
        raise "native revival failed for actor #{a}" if @combat.fainted?(a)
        @revive_at[a]=nil; @due[a]=now
        emit(:revive,actor:a)
      end
    end
    def settle
      return false unless @outcome==:running
      if remaining<=0
        end!(:timeout);return false
      end
      if @combat.hp(BOSS)<=0
        end!(:victory);return false
      end
      detect_faints
      if remaining<=0
        end!(:timeout);return false
      end
      true
    end
    def crossed?(hp,time)
      (!hp.nil? && boss_pct<=hp.to_f)||(!time.nil? && remaining_pct<=time.to_f)
    end
    def shield_tick
      return unless get(@shield,:enabled)
      if @shield_state==:inactive && crossed?(get(@shield,:hp_trigger_pct),get(@shield,:time_trigger_pct))
        @shield_start_hp=@combat.hp(BOSS)
        @combat.shield(true,@shield);@shield_state=:active;@shield_started_this_round=true
        @requests.clear
        @shield_pause_started=now
        emit(:shield_on,hp:@shield_start_hp)
        return :activated
      elsif @shield_state==:active
        loss=@shield_start_hp-@combat.hp(BOSS)
        if loss*100 >= @combat.totalhp(BOSS)*Integer(get(@shield,:hp_loss_pct_to_break))
          @combat.shield(false,@shield);@shield_state=:broken
          @skip_reply.fill(true)
          emit(:shield_break,hp:@combat.hp(BOSS))
          return :broken
        end
      end
    end
    def process_scripts
      @actions.each do |a|
        id=Integer(get(a,:index));next if @script[id]==:done
        trig=get(a,:trigger).to_s; threshold=get(a,:remaining_pct).to_f
        raise "unknown script threshold" unless %w[hp time].include?(trig)
        @script[id]=:queued if (trig=="hp" ? boss_pct : remaining_pct)<=threshold
        next unless @script[id]==:queued
        kind=get(a,:kind).to_s
        if kind=="move"
          next unless @combat.can_script_move?
          next if @participants.all?{|x|@combat.fainted?(x)}
          native_move=get(a,:native_move)
          native_move=@move_resolver.call(Integer(get(a,:move_id))) if native_move.nil? && @move_resolver
          raise "scripted move lacks native mapping #{get(a,:move_id)}" if native_move.nil?
          raise "native scripted move target resolver unavailable" unless @combat.respond_to?(:scripted_action)
          @combat.scripted_action(native_move,rng:@rng)
        elsif kind=="reset_boss"
          @combat.reset_boss
        elsif kind=="reset_players"
          @combat.reset_players
        elsif kind=="drain_tera"
          @participants.each{|x|@charges[x]=[@charges[x]-1,0].max unless @combat.fainted?(x)||@terastal[x]}
        end
        @script[id]=:done
        emit(:boss_script,index:id,kind:kind)
        return unless settle
      end
    end
    def heal_roll
      r=@rng.rand(100)
      HEAL.each{|pct,w|return pct if (r-=w)<0};raise "invalid heal distribution"
    end
    def actor_attack(actor,arg,tera)
      return unless !@combat.fainted?(actor) && settle
      if tera && tera_ready?(actor)
        raise "native Terastallization rejected" unless @combat.tera(actor)
        @terastal[actor]=true
        emit(:tera,actor:actor)
      end
      hp_before=@combat.hp(BOSS)
      result=@combat.action(actor,arg,BOSS)
      hp_after=@combat.hp(BOSS)
      raise "native move returned no actual result" unless result.is_a?(Hash) && result.key?(:damage)
      if hp_after<hp_before && !@terastal[actor]
        @charges[actor]=[@charges[actor]+1,3].min
      end
      emit(:attack,actor:actor,move:arg,damage:[hp_before-hp_after,0].max,hp:hp_after)
    end
    def ordinary_boss_reply(actor,move_index=nil)
      return unless settle && !@combat.fainted?(actor)
      @combat.boss_action(actor,move_index)
      emit(:boss_attack,target:actor)
    end
    def perform(actor,cmd)
      return false unless settle && !@combat.fainted?(actor)
      kind,arg,tera=cmd
      skip=@skip_reply[actor]
      @skip_reply[actor]=false
      if kind==:attack
        raise "native paired action order unavailable" unless @combat.respond_to?(:plan_round)
        plan=@combat.plan_round(actor,arg,boss_reply:!skip)
        order=plan.fetch(:order)
        valid=skip ? order==[:actor] : [[:actor,:boss],[:boss,:actor]].include?(order)
        raise "invalid native paired action order" unless valid
        order.each do |side|
          break unless settle
          if side==:actor
            actor_attack(actor,arg,tera)
          elsif side==:boss
            ordinary_boss_reply(actor,plan.fetch(:boss_move_index))
          end
        end
      elsif kind==:cheer
        return false if @cheers_left[actor]<=0
        heal=arg==:heal ? heal_roll : nil
        @combat.cheer(actor,arg,heal_percent:heal)
        @cheers_left[actor]-=1
        emit(:cheer,actor:actor,kind:arg,heal_percent:heal)
        ordinary_boss_reply(actor) unless skip
      else
        raise "unknown command"
      end
      return true unless settle
      transition=shield_tick
      # Shield appears in a dedicated priority action; pending extra moves are
      # re-evaluated on the next frame instead of interrupting this command pair.
      process_scripts unless transition==:activated
      return true unless settle
      @command_rounds+=1
      if @command_rounds%4==0
        raise "native collective end-round unavailable" unless @combat.respond_to?(:end_raid_round)
        @combat.end_raid_round(shield_imminent:@shield_started_this_round)
        @shield_started_this_round=false
        emit(:round_end,command_rounds:@command_rounds)
        settle
        shield_tick if @outcome==:running
      end
      @due[actor]=now+Float(@timing.after(actor,kind))
      true
    end
    def tick
      return @outcome unless settle
      return @outcome if shield_handshake_pending?
      revive_due
      transition=shield_tick
      return @outcome if transition==:activated
      process_scripts
      return @outcome unless settle
      # Each tick is bounded: one command per lane; no burst replay of elapsed periods.
      @participants.each do |a|
        next if @revive_at[a] || @combat.fainted?(a) || now<@due[a]
        cmd=if a==0
          @requests.delete(a)
        else
          chosen=@combat.choose_move(a)
          chosen.nil? ? nil : [:attack,chosen,false]
        end
        perform(a,cmd) if cmd
        break unless settle
        break if shield_handshake_pending?
      end
      @outcome
    end
    def view
      {
        outcome:@outcome,seconds:remaining,boss_hp:@combat.hp(BOSS),
        boss_totalhp:@combat.totalhp(BOSS),shield:shield?,charges:@charges.dup
      }.merge(terastal:@terastal.dup,cheers:@cheers_left.dup,
        participants:@participants.map{|a|{actor:a,hp:@combat.hp(a),totalhp:@combat.totalhp(a),revive_seconds:@revive_at[a] ? [@revive_at[a]-now,0].max : nil}})
    end
  end
end
