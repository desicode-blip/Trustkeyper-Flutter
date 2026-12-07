import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_assistant.dart';

void main() {
  final now = DateTime(2026, 12, 7);

  test('English call: name, number, budget range, rooms, area, family, move-in', () {
    final h = tk2ExtractTenant(
      'Hello, my name is Ravi Kumar. Number is 98765 43210. Looking for a 2 BHK flat in Kondapur or Gachibowli, '
      'budget 25 to 30 thousand, semi furnished, family of 4 people, vegetarian, no pets, from 1st January.',
      now: now,
    );
    expect(h.name, 'Ravi Kumar');
    expect(h.phone, '9876543210');
    expect(h.rooms, '2 BHK');
    expect(h.space, 'Entire home');
    expect(h.budget, 25000);
    expect(h.budgetFlex, 5000);
    expect(h.furnished, 'Semi');
    expect(h.tenantType, 'Family');
    expect(h.people, 4);
    expect(h.food, 'Veg');
    expect(h.pets, 'no');
    expect(h.moveIn, '2027-01-01');
    expect(h.areas, containsAll(['Kondapur', 'Gachibowli']));
  });

  test('Hinglish: do BHK, pachees hazaar, bachelor, agle mahine', () {
    final h = tk2ExtractTenant('mera naam Suresh hai, do bhk chahiye Madhapur mein, kiraya pachees hazaar tak, bachelor boys, agle mahine', now: now);
    expect(h.name, 'Suresh');
    expect(h.rooms, '2 BHK');
    expect(h.budget, 25000);
    expect(h.tenantType, 'Bachelor male');
    expect(h.moveIn, '2027-01-01');
    expect(h.areas, contains('Madhapur'));
  });

  test('says nothing it did not hear', () {
    final h = tk2ExtractTenant('hello, can you call me later', now: now);
    expect(h.labels, isEmpty);
  });

  test("tenant's own form message fills every box exactly", () {
    final h = tk2ExtractTenant('''My details for a home (TrustKeyper)
Name: Ravi Kumar
Phone: 98765 43210
Home or room: Entire home
BHK: 2 BHK, 3 BHK
Furnished: Semi, Full
Budget a month: 30000
Areas: Gachibowli, Kondapur
Move in: 2027-01-15
Who will stay: Family''');
    expect(h.name, 'Ravi Kumar');
    expect(h.phone, '98765 43210');
    expect(h.rooms, '2 BHK, 3 BHK');
    expect(h.furnished, 'Semi, Full');
    expect(h.budget, 30000);
    expect(h.areas, ['Gachibowli', 'Kondapur']);
    expect(h.moveIn, '2027-01-15');
    expect(h.tenantType, 'Family');
  });
}
