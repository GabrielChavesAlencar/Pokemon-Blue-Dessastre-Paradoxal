# Pilot bridge only: refuses production activation. Coordinates the native combat,
# real-time scheduler and visual scene; world coordinator owns transactional rewards.
module BluePaldeaTeraRaid
  class NativePilotBridge
    class Unsupported < StandardError;end
    Session=Struct.new(:token,:den,:profile,:mapped,:player,:host,:host_origin,:host_before,:boss_source,:combat,:scheduler,:result,:capture,:ball,keyword_init:true)
    NativeResult=Struct.new(:outcome,:boss_hp,:seconds,:handle_id,keyword_init:true)
    def initialize(factory:,boss_builder:,stage_provider:,host_selector:,partner_seed_provider:nil,timing_provider:nil,scene_factory:nil)
      @factory=factory;@boss_builder=boss_builder;@stage_provider=stage_provider;@host_selector=host_selector
      @partner_seed_provider=partner_seed_provider || ->(_den){Random.new_seed & ((1<<64)-1)}
      @timing_provider=timing_provider || ->(rng){PilotTiming.new(rng)}
      @scene_factory=scene_factory || ->(s,c,den){MapIDTeraRaidHUD::Scene.new(s,c,{dark:den["black"]==true,silent:false})}
      @sessions={}
    end
    def authorized?
      defined?(MapIDPortable::ROOT) && File.basename(MapIDPortable::ROOT)=="QA-Unova-Kanto" &&
        File.realpath(System.data_directory)==File.realpath(File.join(MapIDPortable::ROOT,"UserData"))
    end
    def session(handle,token)
      raise Unsupported,"raid bridge disabled outside disposable QA" unless authorized?
      h=@sessions[handle.object_id]
      raise Unsupported,"unrecognized native combat handle" unless h && h.equal?(handle) && h.token.equal?(token)
      h
    end
    # Native Pokemon#form= registers itself through $player.pokedex. Temporary
    # raid actors and unstored candidates must not write the actual Dex. Clone
    # only the actual Dex for this scoped native call; always restore reference.
    def with_isolated_dex(player)
      raise Unsupported,"native Dex owner unavailable" unless player.equal?($player) && player.respond_to?(:pokedex)
      original=player.pokedex
      raise Unsupported,"native Dex storage mismatch" unless player.instance_variable_get(:@pokedex).equal?(original)
      before=MapIDPaldeaRaidWorld::NativeCapture.dex_snapshot(original)
      detached=Marshal.load(Marshal.dump(original))
      raise Unsupported,"native Dex clone aliased original" if detached.equal?(original)
      begin
        player.instance_variable_set(:@pokedex,detached)
        raise Unsupported,"native Dex isolation rejected" unless player.pokedex.equal?(detached)
        yield
      ensure
        player.instance_variable_set(:@pokedex,original)
        unchanged=begin;MapIDPaldeaRaidWorld::NativeCapture.dex_snapshot(original)==before;rescue StandardError;false;end
        unless unchanged
          MapIDPaldeaRaidWorld::NativeCapture.restore_dex(original,before)
          raise Unsupported,"native callback tried to alter original Dex"
        end
      end
    end
    def open_session(token:,den:,profile:,mapped:,player:)
      raise Unsupported,"raid bridge disabled outside disposable QA" unless authorized?
      # A newly authorized Coordinator begin means its prior terminal result was resolved.
      # Keep terminal result available for retry until the next legitimate open.
      @sessions.delete_if{|_id,old|old.result && old.scheduler.outcome!=:running}
      raise Unsupported,"native raid already pending" unless @sessions.empty?
      host=with_isolated_dex(player){@host_selector.call(player)}
      raise Unsupported,"no real active Pokemon selected" unless host
      seed=Integer(den.fetch("seed"))
      stage=Integer(@stage_provider.call(player,den))
      raise Unsupported,"native invalid progression stage" unless stage.between?(0,4)
      boss,team=with_isolated_dex(player) do
        [@boss_builder.battle(profile:profile,seed:seed,mapped:mapped),
         @factory.participants(player:player,host:host,stage:stage,seed:Integer(@partner_seed_provider.call(den)))]
      end
      native_profile=profile.transform_keys(&:to_sym).merge(seed:seed,boss_starts_tera:true)
      native_profile[:shield]=native_profile[:shield].transform_keys(&:to_sym)
      native_profile[:extra_actions]=mapped.fetch(:actions)
      combat=with_isolated_dex(player){NativeCombat.new(boss:boss,participants:team,profile:native_profile)}
      rng=Random.new(seed)
      scheduler=Scheduler.new(combat:combat,profile:native_profile,levels:team.map{|r|r[:pokemon].level},timing:@timing_provider.call(rng),rng:rng)
      h=Session.new(token:token,den:Marshal.load(Marshal.dump(den)),profile:profile,mapped:mapped,player:player,host:team[0].fetch(:source_host),host_origin:team[0].fetch(:origin),host_before:Marshal.dump(team[0].fetch(:source_host)),boss_source:boss,combat:combat,scheduler:scheduler)
      @sessions[h.object_id]=h
      h
    end
    def run(handle,token)
      h=session(handle,token)
      raise Unsupported,"native raid already finished" if h.result
      view=@scene_factory.call(h.scheduler,h.combat,h.den)
      outcome=with_isolated_dex(h.player){view.run}
      raise Unsupported,"scene outcome disagrees with actual scheduler" unless outcome==h.scheduler.outcome
      raise Unsupported,"native raid not finished" unless [:victory,:timeout,:abandoned].include?(outcome)
      # Native original: chosen party Pokemon ends healed; boxed selection's
      # persistent HP/PP/status must stay exactly as it was before entering.
      if h.host_origin==:party
        raise Unsupported,"selected party host disappeared" unless h.player.party.any?{|p|p.equal?(h.host)}
        h.host.heal
        raise Unsupported,"party host not fully healed after raid" unless h.host.hp==h.host.totalhp && h.host.status==:NONE && h.host.moves.all?{|m|m.pp==m.total_pp}
      elsif h.host_origin==:box
        raise Unsupported,"boxed host unexpectedly mutated" unless Marshal.dump(h.host)==h.host_before
      else
        raise Unsupported,"invalid host origin"
      end
      h.result=NativeResult.new(outcome:outcome,boss_hp:h.combat.hp(4),seconds:h.scheduler.remaining,handle_id:h.object_id).freeze
    end
    def verify_result(handle:,token:,result:,den:)
      h=session(handle,token)
      raise Unsupported,"wrong native result or source den" unless h.result && result.equal?(h.result) && h.den==den && result.handle_id==h.object_id
      if result.outcome==:victory
        raise Unsupported,"invalid victory" unless h.scheduler.outcome==:victory && h.combat.hp(4)==0 && result.boss_hp==0 && result.seconds>0
        :victory
      else
        raise Unsupported,"invalid defeat" unless [:timeout,:abandoned].include?(result.outcome) && h.scheduler.outcome==result.outcome
        :loss
      end
    end
    def capture_candidate(handle:,token:,result:,den:,profile:,mapped:,ball:,player:)
      h=session(handle,token)
      raise Unsupported,"invalid capture conditions" unless verify_result(handle:handle,token:token,result:result,den:den)==:victory && player.equal?(h.player) && profile==h.profile && mapped==h.mapped
      raise Unsupported,"capture ball not real" unless ball.is_a?(Symbol) && GameData::Item.exists?(ball) && GameData::Item.get(ball).is_poke_ball?
      return h.capture if h.capture && h.ball==ball
      pk=with_isolated_dex(player){@boss_builder.capture(profile:profile,seed:Integer(den.fetch("seed")),mapped:mapped,player:player,ball:ball,defeated_source:h.boss_source)}
      h.capture=pk;h.ball=ball
      pk
    end
    def verify_capture(handle:,token:,result:,pokemon:,ball:)
      h=session(handle,token)
      h.result && result.equal?(h.result) && h.capture && pokemon.equal?(h.capture) && h.ball==ball && h.scheduler.outcome==:victory
    end
    def cancel_session(handle:,token:)
      h=session(handle,token)
      h.scheduler.abandon if h.scheduler.outcome==:running
      @sessions.delete(h.object_id)
      true
    end
  end
end
