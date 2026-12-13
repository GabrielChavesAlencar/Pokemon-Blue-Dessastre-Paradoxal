# Local signed Galar taxi stops, separate from Fly, the early train, and regional travel NPCs.
# The runtime host must prove the two exact dry stop contacts and real land/ride history.
module BlueGalarRegionalTaxi
  KEY=:@blue_galar_regional_taxi_v1
  MAP={wedgehurst:7001,motostoke:7002}.freeze
  PAIR={motostoke_to_wedgehurst:[:motostoke,:wedgehurst],
        wedgehurst_to_motostoke:[:wedgehurst,:motostoke]}.transform_values(&:freeze).freeze

  def self.configure!(cohort:,stops:,owner:,entitlement:,source_contact:,verify_visit:,verify_map:)
    return false if @active || !defined?(BlueGalarNativeActionTransit) ||
      !defined?(Scene_Map) || !defined?(EventHandlers) ||
      !cohort.is_a?(String) || !cohort.match?(/\A[a-f0-9]{64}\z/) || !stops.is_a?(Hash) ||
      stops.keys.sort!=MAP.keys.sort ||
      ![owner,entitlement,source_contact,verify_visit,verify_map].all?{|value|value.is_a?(Proc)}
    table={}
    stops.each do |name,row|
      return false unless row.is_a?(Hash) && row.keys.sort==[:arrival,:digest] &&
        row[:digest].is_a?(String)&&row[:digest].match?(/\A[a-f0-9]{64}\z/) &&
        row[:arrival].is_a?(Array)&&row[:arrival].length==4 &&
        row[:arrival].all?{|x|x.is_a?(Integer)} && row[:arrival][0]==MAP.fetch(name) &&
        row[:arrival][1,2].all?{|n|n>=1} && [2,4,6,8].include?(row[:arrival][3])
      table[name]={arrival:row[:arrival].dup.freeze,digest:row[:digest].dup.freeze}.freeze
    end
    local=Desk.new(table.freeze,owner,entitlement,source_contact,verify_visit,verify_map)
    return false unless BlueGalarNativeActionTransit.configure!(scope: :galar_taxi,cohort:cohort,
      verify:local.method(:verify_native).to_proc,accepted:local.method(:record_ride).to_proc)
    BlueGalarNativeActionTransit.install!
    @active=local
    true
  end

  def self.active
    @active
  end

  class Desk
    def initialize(stops,owner,entitlement,contact,visit,verify)
      @stops,@owner,@allowed,@contact,@visit,@verify=stops,owner,entitlement,contact,visit,verify
    end

    # Call on a witnessed ordinary visit, not a preview marker or a map editor.
    # This state can safely survive Continue on either side of a Taxi trip.
    def remember_visit(name,receipt)
      who=identity
      return false unless who && MAP.key?(name) && receipt.is_a?(Hash) &&
        mapped?(name) && @visit.call(name,receipt,who)==true
      row=state(who)
      return false unless row
      return true if row[:visited].include?(name)
      write(who,row,visited:(row[:visited]+[name]).sort.freeze)
    end

    def authorize!(key,interpreter)
      return false unless PAIR.key?(key) && !@prompt
      who=identity
      row=who && state(who)
      from,to=PAIR.fetch(key)
      return false unless row && row[:visited].include?(from) && row[:visited].include?(to) &&
        eligible?(who,from,interpreter)
      @prompt=true
      began=true
      name=to==:motostoke ? "Motostoke" : "Wedgehurst"
      return false unless pbConfirmMessage("Pegar o Táxi Aéreo para #{name}?")
      return false unless identity==who && state(who)==row && eligible?(who,from,interpreter)
      ticket={token:key,source:$game_map,target:@stops.fetch(to)[:arrival],owner:who,
              interpreter:interpreter,state:row,from:from,to:to}.freeze
      BlueGalarNativeActionTransit.arm(:galar_taxi,ticket)
    ensure
      @prompt=false if began
    end

    def verify_native(step,ticket,who)
      return false unless identity==who && state(who)==ticket[:state] && @allowed.call(who[0])==true
      case step
      when :arm,:depart
        eligible?(who,ticket[:from],ticket[:interpreter],pending: step==:depart)
      when :arrival
        mapped?(ticket[:to]) && @verify.call($game_map,ticket[:to],@stops.fetch(ticket[:to])[:digest])==true
      else
        false
      end
    end

    def record_ride(witness)
      ticket=witness[:ticket]
      who=witness[:owner]
      row=who && state(who)
      return false unless row && witness[:scope]==:galar_taxi && identity==who &&
        ticket[:state]==row && witness[:native_map].equal?($game_map) && mapped?(ticket[:to]) &&
        witness[:at]==@stops.fetch(ticket[:to])[:arrival] && @allowed.call(who[0])==true
      count=row[:trips]
      return false if count>=65535
      write(who,row,trips:count+1)
    end

    private
    def identity
      who=@owner.call
      return nil unless who.is_a?(Array)&&who.length==4&&who[0]&&who[1]&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&$player.id==who[2]&&who[3].is_a?(Integer)
      who
    end

    def state(who)
      base={schema:1,owner:who[2],starter:who[3],visited:[].freeze,trips:0}.freeze
      return base unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash) && row.keys.sort==base.keys.sort &&
        row.values_at(:schema,:owner,:starter)==base.values_at(:schema,:owner,:starter) &&
        row[:visited].is_a?(Array) && (row[:visited]-MAP.keys).empty? && row[:visited]==row[:visited].uniq.sort &&
        row[:trips].is_a?(Integer) && row[:trips].between?(0,65535)
      row
    end

    def write(who,row,**delta)
      return false unless identity==who && state(who)==row
      who[0].instance_variable_set(KEY,row.merge(delta).freeze)
      true
    end

    def mapped?(stop)
      $game_map && $game_map.map_id==MAP.fetch(stop) &&
        @verify.call($game_map,stop,@stops.fetch(stop)[:digest])==true
    end

    def eligible?(who,from,i,pending:false)
      mapped?(from) && @allowed.call(who[0])==true && $game_temp &&
        !$game_temp.in_battle && ($game_temp.player_transferring==pending) &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        @contact.call(from,i,@stops.fetch(from),who)==true
    end
  end
  private_constant :Desk
end
