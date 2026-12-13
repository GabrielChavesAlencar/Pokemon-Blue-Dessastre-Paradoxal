# frozen_string_literal: true

# The installed battle engine only has two sides. A four-way demonstration
# uses this isolated turn runner rather than mislabelling a 1-vs-3 battle.
# It reads battle stats and type charts from Blue, without mutating a Pokémon,
# bag, XP, PP, HP, status, held item, or regular battle rules.
module BlueAlolaV01RoyalRound
  Action=Struct.new(:id,:name,:type,:power,:accuracy,:category,:priority,:pp,:effect,:spread,keyword_init:true)
  Fighter=Struct.new(:label,:name,:level,:types,:max_hp,:hp,:atk,:defense,:spatk,:spdef,:speed,:actions,:z_type,
                    keyword_init:true)
  Choice=Struct.new(:move,:target,:z,keyword_init:true)
  STRUGGLE=Action.new(id: :STRUGGLE,name:"Struggle",type:nil,power:50,accuracy:0,category:0,
                      priority:0,pp:nil,effect: :recoil,spread:false).freeze
  RULESET=1

  class Round
    attr_reader :actors,:turn,:fallen,:kos,:logs
    def initialize(actors,multiplier:,rng:Random.new)
      raise ArgumentError,"Royal requires four healthy entrants" unless actors.length==4 &&
        actors.all? { |a| a.hp>0 && a.hp<=a.max_hp && a.level>0 && a.actions.is_a?(Array) }
      @actors=actors.map { |a| a.dup.freeze }.freeze
      @hp=actors.map(&:hp)
      @pp=actors.map { |a| a.actions.map(&:pp) }
      @kos=[0,0,0,0]
      @z=[false,false,false,false]
      @turn=0
      @fallen=nil
      @guarded=[false,false,false,false]
      @logs=[]
      @rng=rng
      @multiplier=multiplier
    end

    def hp(i); @hp.fetch(i); end
    def finished?; !@fallen.nil?; end
    def targets(i); (0...4).reject { |j| i==j || hp(j)<=0 }; end
    def options(i)
      a=@actors.fetch(i)
      good=a.actions.each_index.select { |n| @pp[i][n]>0 }
      return [-1,*good] unless good.any? { |n| a.actions[n].power>0 && targets(i).any? { |j| multiplier(a.actions[n].type,j)>0 } }
      good
    end
    def action(i,n); n==-1 ? STRUGGLE : @actors.fetch(i).actions.fetch(n); end
    def z_available?(i,n)
      p=action(i,n)
      !@z.fetch(i) && p.power>0 && p.type && p.type==@actors.fetch(i).z_type
    end

    def multiplier(type,target)
      return 1.0 unless type
      @multiplier.call(type,@actors.fetch(target).types)
    end

    def ai(i)
      choices=options(i).flat_map do |n|
        p=action(i,n)
        targets(i).map do |j|
          s=p.power*multiplier(p.type,j)
          s+=20 if p.power>0 && hp(j)*3<@actors[j].max_hp
          s+=@rng.rand(36)
          [s,Choice.new(move:n,target:j,z:z_available?(i,n) && p.power>0)]
        end
      end
      choices.max_by(&:first).last
    end

    def valid?(i,c)
      c.is_a?(Choice) && options(i).include?(c.move) && targets(i).include?(c.target) &&
        (!c.z || z_available?(i,c.move))
    end

    def step(choices)
      raise ArgumentError,"round ended" if finished?
      raise ArgumentError,"unsupported action, occupied side, or self-target" unless choices.length==4 &&
        choices.each_with_index.all? { |c,i| valid?(i,c) }
      @turn+=1
      @logs=[]
      @guarded=[false,false,false,false]
      order=(0...4).sort_by { |i| [-action(i,choices[i].move).priority,-@actors[i].speed,@rng.rand] }
      order.each do |i|
        break if finished?
        execute(i,choices[i])
      end
      @logs.dup
    end

    def winners
      return [] unless finished?
      best=(0...4).map { |i| points(i) }.max
      (0...4).select { |i| points(i)==best }
    end

    def points(i); @kos.fetch(i)+(hp(i)>0 ? 1 : 0); end

    private

    def execute(i,c)
      u=@actors.fetch(i)
      p=action(i,c.move)
      @pp[i][c.move]-=1 unless c.move==-1
      @z[i]=true if c.z
      @logs<<"#{u.label}: #{u.name} usou #{c.z ? "Breakneck Blitz" : p.name}!"
      if p.effect==:protect
        @guarded[i]=true
        return
      end
      candidates=p.spread && !c.z ? targets(i) : [c.target]
      power=c.z ? zpower(p.power) : p.power
      candidates.each do |j|
        break if finished?
        next if p.accuracy>0 && !c.z && @rng.rand(100)>=p.accuracy
        ef=multiplier(p.type,j)
        next if ef<=0
        next if @guarded[j] && !c.z
        v=@actors.fetch(j)
        atk,df=p.category==1 ? [u.spatk,v.spdef] : [u.atk,v.defense]
        damage=((2*u.level/5+2)*power*[atk,1].max/[df,1].max/50+2)
        damage*=ef
        damage*=1.5 if p.type && u.types.include?(p.type)
        damage*=0.75 if candidates.length>1
        damage*=0.25 if @guarded[j]
        damage*=(@rng.rand(85..100)/100.0)
        hit(j,[damage.floor,1].max,i)
      end
      hit(i,[@actors[i].max_hp/4,1].max,nil) if p.effect==:recoil && !finished?
    end

    def hit(i,damage,source)
      @hp[i]=[hp(i)-damage,0].max
      @logs<<"#{@actors[i].name}: #{hp(i)}/#{@actors[i].max_hp} PS"
      return if hp(i)>0
      @fallen=i
      @kos[source]+=1 if source
      @logs<<"#{@actors[i].name} desmaiou. A demonstração terminou."
    end

    def zpower(power)
      [[55,100],[65,120],[75,140],[85,160],[95,175],[100,180],
       [110,185],[125,190],[130,195]].each { |p,z| return z if power<=p }
      200
    end
  end
end
