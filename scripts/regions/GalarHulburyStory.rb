# Hulbury progression for the reviewed Windows MapID story. Load alone
# registers nothing; native event pages must verify the physical contact.
module BlueGalarHulburyStory
  MAP=7004
  KEY=:@blue_galar_hulbury_story_v1
  ORDER=[:nessa_lighthouse,:rose_and_sonia_lunch,:hop_after_nessa].freeze

  def self.bind(owner:,arrival:,water_badge:,contact:)
    return nil unless [owner,arrival,water_badge,contact].all?{|fn|fn.is_a?(Proc)}
    Controller.new(owner,arrival,water_badge,contact)
  end

  class Controller
    def initialize(owner,arrival,water_badge,contact)
      @owner,@arrival,@badge,@contact=owner,arrival,water_badge,contact
      @recording=false
    end

    def allow?(destination)
      id=current
      row=id&&state(id)
      return false unless row
      done=row[:done]
      case destination
      when :stadium_mission then done.include?(:nessa_lighthouse)
      when :captains_table then done.include?(:nessa_lighthouse)&&@badge.call(id)==true
      when :retaliate_reward then done.include?(:rose_and_sonia_lunch)&&@badge.call(id)==true
      when :hop_briefing then done.last==:rose_and_sonia_lunch&&@badge.call(id)==true
      when :mine2 then done.last==:hop_after_nessa&&@badge.call(id)==true
      else false
      end
    end

    # Completion comes from a verified native conversation end, not merely
    # entering the city/restaurant or showing a dialogue. No reward here.
    def record!(event,proof)
      return false if @recording
      id=current
      row=id&&state(id)
      return false unless row&&ORDER.fetch(row[:done].size,nil)==event&&ORDER.include?(event)&&
        proof.is_a?(Hash)&&proof.values_at(:owner,:starter,:completed)==[id[2],id[3],true]
      return false unless prerequisites?(event,id)
      @recording=true
      begin
        return false unless @contact.call(event,proof,id)==true&&prerequisites?(event,id)&&current==id&&state(id)==row
        id[0].instance_variable_set(KEY,row.merge(done:(row[:done]+[event]).freeze).freeze)
        true
      ensure
        @recording=false
      end
    end

    private
    def prerequisites?(event,id)
      return false unless $game_map
      if event==:rose_and_sonia_lunch
        # The geometry role will be certified by the restaurant attestor;
        # mere exterior travel or a synthetic badge is not a lunch receipt.
        return $game_map.map_id!=MAP&&@badge.call(id)==true
      end
      return false unless $game_map.map_id==MAP
      event==:nessa_lighthouse ? @arrival.call(id)==true : @badge.call(id)==true
    end

    def current
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.size==4&&id[0]&&id[1]&&
        $PokemonGlobal.equal?(id[0])&&$player.equal?(id[1])&&$player.id.eql?(id[2])&&
        id[2].is_a?(Integer)&&id[3].is_a?(Integer)&&id[3].between?(0,0xffff_ffff)
      id
    end

    def state(id)
      seed={schema:1,owner:id[2],starter:id[3],done:[].freeze}.freeze
      return seed unless id[0].instance_variable_defined?(KEY)
      row=id[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==seed.keys.sort&&
        row.values_at(:schema,:owner,:starter).eql?(seed.values_at(:schema,:owner,:starter))&&
        row[:done].is_a?(Array)&&row[:done].size<=ORDER.size&&row[:done]==ORDER.first(row[:done].size)
      row
    end
  end
  private_constant :Controller
end
