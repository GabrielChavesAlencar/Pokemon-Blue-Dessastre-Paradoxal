require_relative "galar_b03_bede_duel_witness"
w=BlueBedeDuelWitness::Outcome
arr=[]
[1,2].each do |goal|
 b=Object.new;t=w.new(goal)
 t.started(b,true);t.command(b);t.graphics(b,goal,goal);t.callback(goal,true)
 raise "outcome lost" unless t.returned(goal)==goal
 arr<<goal
end
checks=[
 ->{ w.new(1).started(Object.new,false) },
 ->{ w.new(1).returned(1) },
 ->{ t=w.new(1); b=Object.new;t.started(b,true);t.started(b,true) },
 ->{ t=w.new(1); b=Object.new;t.started(b,true);t.graphics(b,1,1) },
 ->{ t=w.new(1); b=Object.new;t.started(b,true);t.command(Object.new) },
 ->{ t=w.new(1); b=Object.new;t.started(b,true);t.command(b);t.graphics(b,2,2) },
 ->{ t=w.new(2); b=Object.new;t.started(b,true);t.command(b);t.graphics(b,2,2);t.callback(2,false) },
 ->{ t=w.new(2); b=Object.new;t.started(b,true);t.command(b);t.graphics(b,2,2);t.callback(2,true);t.returned(true) }
]
checks.each do |c|
 begin
   c.call
 rescue RuntimeError
   next
 end
 raise "unguarded false battle witness"
end
puts "BEDE_DUEL_PREFLIGHT_OK cases=#{arr.size+checks.size}"
