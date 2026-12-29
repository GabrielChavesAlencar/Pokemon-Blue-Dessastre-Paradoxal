# Inactive static/strong encounter service. Only records with exact native
# spawn ownership and story gate evidence may be installed. Gifts, fossils,
# trainers, legendaries and Kabu mission are not routed to this service.
module MapIDGalarStaticEncounters
  class Controller
    def initialize(records:,state:,today:,guard:,battle:,scaler:)
      @records,@state,@today,@guard,@battle,@scaler=records,state,today,guard,battle,scaler
      @busy=false
    end
    def interact!(key,ctx)
      t=@records[key]
      return false if @busy || !t || t[:approved]!=true || ctx[:region].to_s!='GALAR'
      return false unless ['strong_wanderer','fixed_special','glimwood_mushroom'].include?(t[:kind].to_s)
      return false unless [:unique,:daily,:visit].include?(t[:respawn])
      return false unless ctx[:map]==t[:map] && @guard.call(t,ctx)
      owner=t[:state_key] || key
      receipt=t[:respawn]==:unique ? :permanent : t[:respawn]==:daily ? @today.call : ctx[:visit_id]
      return false if receipt.nil? || @state[owner]==receipt
      identity=t[:identity]
      return false unless identity && (!defined?(GameData::Species) || GameData::Species.exists?(identity))
      level=@scaler.call
      return false unless level.is_a?(Integer) && level.between?(1,100)
      @busy=true
      begin
        result=@battle.call(identity,level,t,ctx)
        # callback returns :caught or :defeated if resolved, :fled if source
        # says flee consumes it (explicit flag), false if no battle launched.
        if [:caught,:defeated].include?(result) || (result==:fled && t[:flee_consumes]==true)
          @state[owner]=receipt
        end
        [:caught,:defeated,:fled].include?(result)
      ensure
        @busy=false
      end
    end
  end
end

