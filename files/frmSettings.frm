VERSION 5.00
Begin VB.Form frmSettings
   Caption         =   "CameraCut D24 Settings"
   ClientHeight    =   3900
   ClientLeft      =   120
   ClientTop       =   465
   ClientWidth     =   7200
   Begin VB.CheckBox chkUseColors
      Caption         =   "Use per-colour settings"
      Height          =   300
      Left            =   240
      TabIndex        =   0
      Top             =   180
      Width           =   3000
   End
   Begin VB.CheckBox chkMachineFS
      Caption         =   "Use machine force/speed"
      Height          =   300
      Left            =   3600
      TabIndex        =   1
      Top             =   180
      Width           =   3300
   End
   Begin VB.Label lblColor
      Caption         =   "Color"
      Height          =   240
      Left            =   240
      TabIndex        =   2
      Top             =   720
      Width           =   1200
   End
   Begin VB.Label lblTool
      Caption         =   "Tool"
      Height          =   240
      Left            =   1700
      TabIndex        =   3
      Top             =   720
      Width           =   700
   End
   Begin VB.Label lblForce
      Caption         =   "Force"
      Height          =   240
      Left            =   2500
      TabIndex        =   4
      Top             =   720
      Width           =   700
   End
   Begin VB.Label lblSpeed
      Caption         =   "Speed"
      Height          =   240
      Left            =   3300
      TabIndex        =   5
      Top             =   720
      Width           =   700
   End
   Begin VB.Label lblSeq
      Caption         =   "Order"
      Height          =   240
      Left            =   4100
      TabIndex        =   6
      Top             =   720
      Width           =   700
   End
   Begin VB.Label lblBlack
      Caption         =   "black"
      Height          =   240
      Left            =   240
      TabIndex        =   7
      Top             =   1050
      Width           =   1200
   End
   Begin VB.ComboBox txtBlackTool
      Style           =   2
      Height          =   285
      Left            =   1700
      TabIndex        =   8
      Top             =   1050
      Width           =   600
   End
   Begin VB.TextBox txtBlackForce
      Height          =   285
      Left            =   2500
      TabIndex        =   9
      Top             =   1050
      Width           =   600
   End
   Begin VB.TextBox txtBlackSpeed
      Height          =   285
      Left            =   3300
      TabIndex        =   10
      Top             =   1050
      Width           =   600
   End
   Begin VB.ComboBox txtBlackSeq
      Style           =   0
      Height          =   285
      Left            =   4100
      TabIndex        =   11
      Top             =   1050
      Width           =   600
   End
   Begin VB.Label lblGreen
      Caption         =   "green"
      Height          =   240
      Left            =   240
      TabIndex        =   12
      Top             =   1430
      Width           =   1200
   End
   Begin VB.ComboBox txtGreenTool
      Style           =   2
      Height          =   285
      Left            =   1700
      TabIndex        =   13
      Top             =   1430
      Width           =   600
   End
   Begin VB.TextBox txtGreenForce
      Height          =   285
      Left            =   2500
      TabIndex        =   14
      Top             =   1430
      Width           =   600
   End
   Begin VB.TextBox txtGreenSpeed
      Height          =   285
      Left            =   3300
      TabIndex        =   15
      Top             =   1430
      Width           =   600
   End
   Begin VB.ComboBox txtGreenSeq
      Style           =   0
      Height          =   285
      Left            =   4100
      TabIndex        =   16
      Top             =   1430
      Width           =   600
   End
   Begin VB.Label lblYellow
      Caption         =   "yellow"
      Height          =   240
      Left            =   240
      TabIndex        =   17
      Top             =   1810
      Width           =   1200
   End
   Begin VB.ComboBox txtYellowTool
      Style           =   2
      Height          =   285
      Left            =   1700
      TabIndex        =   18
      Top             =   1810
      Width           =   600
   End
   Begin VB.TextBox txtYellowForce
      Height          =   285
      Left            =   2500
      TabIndex        =   19
      Top             =   1810
      Width           =   600
   End
   Begin VB.TextBox txtYellowSpeed
      Height          =   285
      Left            =   3300
      TabIndex        =   20
      Top             =   1810
      Width           =   600
   End
   Begin VB.ComboBox txtYellowSeq
      Style           =   0
      Height          =   285
      Left            =   4100
      TabIndex        =   21
      Top             =   1810
      Width           =   600
   End
   Begin VB.Label lblRed
      Caption         =   "red"
      Height          =   240
      Left            =   240
      TabIndex        =   22
      Top             =   2190
      Width           =   1200
   End
   Begin VB.ComboBox txtRedTool
      Style           =   2
      Height          =   285
      Left            =   1700
      TabIndex        =   23
      Top             =   2190
      Width           =   600
   End
   Begin VB.TextBox txtRedForce
      Height          =   285
      Left            =   2500
      TabIndex        =   24
      Top             =   2190
      Width           =   600
   End
   Begin VB.TextBox txtRedSpeed
      Height          =   285
      Left            =   3300
      TabIndex        =   25
      Top             =   2190
      Width           =   600
   End
   Begin VB.ComboBox txtRedSeq
      Style           =   0
      Height          =   285
      Left            =   4100
      TabIndex        =   26
      Top             =   2190
      Width           =   600
   End
   Begin VB.Label lblOther
      Caption         =   "other"
      Height          =   240
      Left            =   240
      TabIndex        =   27
      Top             =   2570
      Width           =   1200
   End
   Begin VB.ComboBox txtOtherTool
      Style           =   2
      Height          =   285
      Left            =   1700
      TabIndex        =   28
      Top             =   2570
      Width           =   600
   End
   Begin VB.TextBox txtOtherForce
      Height          =   285
      Left            =   2500
      TabIndex        =   29
      Top             =   2570
      Width           =   600
   End
   Begin VB.TextBox txtOtherSpeed
      Height          =   285
      Left            =   3300
      TabIndex        =   30
      Top             =   2570
      Width           =   600
   End
   Begin VB.ComboBox txtOtherSeq
      Style           =   0
      Height          =   285
      Left            =   4100
      TabIndex        =   31
      Top             =   2570
      Width           =   600
   End
   Begin VB.Label lblNote
      Caption         =   "Order: higher value is cut later. Use machine force/speed ignores per-colour FS/VS. Tool must be P0 or P1."
      Height          =   360
      Left            =   240
      TabIndex        =   32
      Top             =   2980
      Width           =   6800
   End
   Begin VB.CommandButton cmdSave
      Caption         =   "Save"
      Height          =   375
      Left            =   240
      TabIndex        =   33
      Top             =   3420
      Width           =   1600
   End
   Begin VB.CommandButton cmdClose
      Caption         =   "Close"
      Height          =   375
      Left            =   2100
      TabIndex        =   34
      Top             =   3420
      Width           =   1200
   End
End
Attribute VB_Name = "frmSettings"
Attribute VB_GlobalNameSpace = False
Attribute VB_Creatable = False
Attribute VB_PredeclaredId = True
Attribute VB_Exposed = False
Private OldSeq(0 To 4) As String
Private Loading As Boolean

Private Function CfgFile() As String
    CfgFile = Environ("HOME") & "/.config/cameracut/color_rules.ini"
End Function

Private Sub UserForm_Initialize()
    Loading = True
    InitCombos
    SetDefaults
    Dim f As Integer, line As String, pos As Integer
    Dim key As String, val As String, a As Variant
    On Error Resume Next
    Open CfgFile For Input As #1
    If Err.Number <> 0 Then
        On Error GoTo 0
        SetOldSeq
        Loading = False
        Exit Sub
    End If
    On Error GoTo 0
    Do Until EOF(1)
        Line Input #1, line
        pos = InStr(line, "=")
        If pos > 0 Then
            key = LCase(Trim(Left(line, pos - 1)))
            val = Trim(Mid(line, pos + 1))
            If key = "use_colors" Then
                chkUseColors.Value = (val = "1" Or LCase(val) = "true")
            ElseIf key = "use_machine_fs" Then
                chkMachineFS.Value = (val = "1" Or LCase(val) = "true")
            Else
                a = Split(val, ",")
                If UBound(a) >= 3 Then
                    SetRow key, Trim(a(0)), Trim(a(1)), Trim(a(2)), Trim(a(3))
                End If
            End If
        End If
    Loop
    Close #1
End Sub

Private Sub chkUseColors_Click()
    If chkUseColors.Value = True Then
        chkMachineFS.Value = False
    End If
End Sub

Private Sub chkMachineFS_Click()
    If chkMachineFS.Value = True Then
        chkUseColors.Value = False
    End If
End Sub

Private Sub InitCombos()
    Dim c As Variant, nm As String, i As Integer
    For Each c In Array("Black", "Green", "Yellow", "Red", "Other")
        InitCombo "txt" & c & "Tool", Array("P0", "P1")
        InitCombo "txt" & c & "Seq", Array("1", "2", "3", "4", "5", "6", "7", "8", "9", "10")
    Next c
End Sub

Private Sub InitCombo(nm As String, items As Variant)
    Dim cb As Object, i As Integer
    Set cb = Me.Controls(nm)
    cb.Clear
    For i = LBound(items) To UBound(items)
        cb.AddItem items(i)
    Next i
End Sub

Private Sub SetOldSeq()
    OldSeq(0) = Trim(Me.Controls("txtBlackSeq").Text)
    OldSeq(1) = Trim(Me.Controls("txtGreenSeq").Text)
    OldSeq(2) = Trim(Me.Controls("txtYellowSeq").Text)
    OldSeq(3) = Trim(Me.Controls("txtRedSeq").Text)
    OldSeq(4) = Trim(Me.Controls("txtOtherSeq").Text)
End Sub

Private Sub SeqChanged(idx As Integer)
    If Loading Then Exit Sub
    Dim names As Variant, nm As String, otherNm As String
    Dim newv As String, i As Integer
    names = Array("black", "green", "yellow", "red", "other")
    nm = UCase(Left(names(idx), 1)) & Mid(names(idx), 2)
    newv = Trim(Me.Controls("txt" & nm & "Seq").Text)
    If newv = "" Then Exit Sub
    For i = 0 To UBound(names)
        If i <> idx Then
            otherNm = UCase(Left(names(i), 1)) & Mid(names(i), 2)
            If Trim(Me.Controls("txt" & otherNm & "Seq").Text) = newv Then
                Me.Controls("txt" & otherNm & "Seq").Text = OldSeq(idx)
            End If
        End If
    Next i
    OldSeq(idx) = newv
End Sub

Private Sub SetDefaults()
    chkUseColors.Value = False
    chkMachineFS.Value = True
    SetRow "black", "P0", "40", "7", "1"
    SetRow "green", "P1", "25", "7", "2"
    SetRow "yellow", "P1", "25", "7", "3"
    SetRow "other", "P1", "55", "7", "4"
    SetRow "red", "P1", "52", "7", "5"
End Sub

Private Sub SetRow(c As String, t As String, f As String, s As String, q As String)
    Dim nm As String
    nm = UCase(Left(c, 1)) & Mid(c, 2)
    Me.Controls("txt" & nm & "Tool").Text = t
    Me.Controls("txt" & nm & "Force").Text = f
    Me.Controls("txt" & nm & "Speed").Text = s
    Me.Controls("txt" & nm & "Seq").Text = q
End Sub

Private Sub cmdSave_Click()
    If chkUseColors.Value = True And chkMachineFS.Value = True Then
        MsgBox "Choose per-colour settings or machine force/speed, not both."
        Exit Sub
    End If
    Dim colors As Variant, i As Integer
    Dim c As String, nm As String, t As String, f As String, s As String, q As String
    Dim seen As String
    colors = Array("black", "green", "yellow", "other", "red")
    For i = 0 To UBound(colors)
        c = colors(i)
        nm = UCase(Left(c, 1)) & Mid(c, 2)
        t = UCase(Trim(Me.Controls("txt" & nm & "Tool").Text))
        f = Trim(Me.Controls("txt" & nm & "Force").Text)
        s = Trim(Me.Controls("txt" & nm & "Speed").Text)
        q = Trim(Me.Controls("txt" & nm & "Seq").Text)
        If t <> "P0" And t <> "P1" Then
            MsgBox c & ": tool must be P0 or P1."
            Exit Sub
        End If
        If Not IsNumeric(f) Or Not IsNumeric(s) Or Not IsNumeric(q) Then
            MsgBox c & ": force, speed and order must be numbers."
            Exit Sub
        End If
    Next i
    seen = ""
    For i = 0 To UBound(colors)
        c = colors(i)
        nm = UCase(Left(c, 1)) & Mid(c, 2)
        q = Trim(Me.Controls("txt" & nm & "Seq").Text)
        If InStr("," & seen & ",", "," & q & ",") > 0 Then
            MsgBox "Order values must be unique."
            Exit Sub
        End If
        If seen = "" Then seen = q Else seen = seen & "," & q
    Next i
    Open CfgFile For Output As #1
    If chkUseColors.Value = True Then Print #1, "use_colors=1" Else Print #1, "use_colors=0"
    If chkMachineFS.Value = True Then Print #1, "use_machine_fs=1" Else Print #1, "use_machine_fs=0"
    For i = 0 To UBound(colors)
        c = colors(i)
        nm = UCase(Left(c, 1)) & Mid(c, 2)
        Print #1, c & "=" & UCase(Trim(Me.Controls("txt" & nm & "Tool").Text)) & "," & Trim(Me.Controls("txt" & nm & "Force").Text) & "," & Trim(Me.Controls("txt" & nm & "Speed").Text) & "," & Trim(Me.Controls("txt" & nm & "Seq").Text)
    Next i
    Close #1
    MsgBox "Color settings saved."
End Sub

Private Sub cmdClose_Click()
    Unload Me
End Sub

Private Sub txtBlackSeq_Click()
    SeqChanged 0
End Sub

Private Sub txtGreenSeq_Click()
    SeqChanged 1
End Sub

Private Sub txtYellowSeq_Click()
    SeqChanged 2
End Sub

Private Sub txtRedSeq_Click()
    SeqChanged 3
End Sub

Private Sub txtOtherSeq_Click()
    SeqChanged 4
End Sub

