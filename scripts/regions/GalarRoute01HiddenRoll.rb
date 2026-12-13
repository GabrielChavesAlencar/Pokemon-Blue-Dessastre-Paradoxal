# True hidden-grass method only. A trusted composed build must separately
# authorize its native step producer, exact map revision and encounter rate.
# Zero registrations or automatic callbacks in this source.
module BlueGalarHiddenRoll
  WEIGHTS={SKWOVET:40,BLIPBUG:30,CATERPIE:15,GRUBBIN:10,HOOTHOOT:5}.freeze
  MIN=2
  MAX=5
  COMPONENTS={
    north_inner:[[19,6],[20,6],[21,6],[22,6],[18,7],[19,7],[20,7],[21,7]],
    north_east:[[23,7],[22,8],[23,8],[24,8],[23,9],[24,9],[25,9],[24,10],[25,10],[26,10],[25,11]],
    south_east:[[24,16],[25,16],[26,16],[23,17],[24,17],[25,17],[22,18],[23,18],[24,18],[22,19]],
    south_inner:[[19,18],[16,19],[17,19],[18,19],[19,19],[20,19],[16,20],[17,20],[18,20],[19,20],[20,20],[16,21],[17,21]]
  }.transform_values{|band| band.map(&:freeze).freeze}.freeze
  PINS={}.freeze
  def self.configure!(revision:,chance_ppm:,authentic_step:,stock_allowed:,random:)
    raise ArgumentError,"no approved hidden-grass producer or chance" unless revision && PINS.key?(revision) && PINS[revision]==chance_ppm && !@active
    @active=Selector.new(revision,chance_ppm,authentic_step,stock_allowed,random)
  end
  def self.active;@active;end

  class Selector
    def initialize(revision,chance,step,allowed,rng)
      unless revision.is_a?(String)&&revision.match?(/\A[0-9a-f]{64}\z/) &&
        chance.is_a?(Integer)&&chance.between?(1,1_000_000) && [step,allowed,rng].all?{|p|p.is_a?(Proc)}
        raise ArgumentError,"missing certified map, step, repel/ability policy or rate"
      end
      @revision,@chance,@step,@allowed,@random=revision.dup.freeze,chance,step,allowed,rng
      @last=0
    end

    # The attestor must identify a genuine completed cardinal movement
    # instead of a direction change, Sweet Scent, or an event scripted call.
    # Step serials are process-local, monotonically increasing and single-use.
    def choose!(proof,edition,repel:)
      return nil if @busy || ![:sword,:shield].include?(edition) || ![true,false].include?(repel)
      @busy=true
      begin
        t=@step.call(proof)
        return nil unless t.is_a?(Hash)&&t.keys.sort==%i[method revision serial map from to live_event].sort &&
          t[:method]==:native_step && t[:revision]==@revision && t[:map]==7011 && t[:live_event]==false &&
          t[:serial].is_a?(Integer)&&t[:serial]>@last && point?(t[:from])&&point?(t[:to]) &&
          t[:from].zip(t[:to]).sum{|a,b|(a-b).abs}==1 && COMPONENTS.values.any?{|cells|cells.include?(t[:to])}
        # Consumed even if the RNG or Repel rejects the opportunity.
        @last=t[:serial]
        return nil if random(1_000_000)>=@chance
        roll=random(100)
        species=WEIGHTS.find{|_,n|roll-=n;roll<0}.first
        level=MIN+random(MAX-MIN+1)
        return nil unless @allowed.call(species,level,repel,proof)==true
        {method: :hidden_grass,edition:edition,species:species,level:level,
         producer_proof:proof,serial:t[:serial]}.freeze
      ensure
        @busy=false
      end
    end

    private
    def point?(xy)
      xy.is_a?(Array)&&xy.size==2&&xy.all?{|n|n.is_a?(Integer)}&&xy[0].between?(0,29)&&xy[1].between?(0,25)
    end
    def random(n)
      v=@random.call(n)
      raise "Galar RNG outside bounds" unless v.is_a?(Integer)&&v>=0&&v<n
      v
    end
  end
  private_constant :Selector
end
